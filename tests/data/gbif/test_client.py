"""HTTP mock tests for the GBIF client."""

from __future__ import annotations

import httpx
import pytest
import respx

from mcp_brasil.data.gbif import client
from mcp_brasil.data.gbif.constants import (
    OCCURRENCE_SEARCH_URL,
    SPECIES_DETAIL_URL,
    SPECIES_MATCH_URL,
    SPECIES_SEARCH_URL,
)


class TestBuscarEspecies:
    @pytest.mark.asyncio
    @respx.mock
    async def test_searches_species_with_group_and_habitat(self) -> None:
        route = respx.get(SPECIES_SEARCH_URL).mock(
            return_value=httpx.Response(
                200,
                json={
                    "count": 1,
                    "results": [
                        {
                            "key": 5219426,
                            "scientificName": "Panthera onca (Linnaeus, 1758)",
                            "canonicalName": "Panthera onca",
                            "kingdom": "Animalia",
                            "phylum": "Chordata",
                            "class": "Mammalia",
                            "order": "Carnivora",
                            "family": "Felidae",
                            "rank": "SPECIES",
                            "taxonomicStatus": "ACCEPTED",
                            "extinct": False,
                            "habitats": ["TERRESTRIAL"],
                            "vernacularNames": [
                                {"vernacularName": "Jaguar", "language": "eng"},
                                {"vernacularName": "Onça-pintada", "language": "por"},
                            ],
                        }
                    ],
                },
            )
        )
        result = await client.buscar_especies(
            nome="Panthera onca",
            grupo="mamiferos",
            habitat="terrestre",
            extinta=False,
        )
        assert len(result) == 1
        assert result[0].key == 5219426
        assert result[0].nome_popular == "Onça-pintada"
        assert result[0].extinta is False
        assert result[0].habitats == ["TERRESTRIAL"]

        req_url = str(route.calls[0].request.url)
        assert "highertaxonKey=359" in req_url
        assert "habitat=TERRESTRIAL" in req_url
        assert "isExtinct=false" in req_url

    @pytest.mark.asyncio
    async def test_invalid_group_raises(self) -> None:
        with pytest.raises(ValueError, match="Grupo taxonômico desconhecido"):
            await client.buscar_especies(grupo="dragoes")


class TestObterEspecie:
    @pytest.mark.asyncio
    @respx.mock
    async def test_fetches_species_and_vernacular_names(self) -> None:
        respx.get(f"{SPECIES_DETAIL_URL}/2479586").mock(
            return_value=httpx.Response(
                200,
                json={
                    "key": 2479586,
                    "scientificName": "Cyanopsitta spixii (Wagler, 1832)",
                    "canonicalName": "Cyanopsitta spixii",
                    "kingdom": "Animalia",
                    "phylum": "Chordata",
                    "class": "Aves",
                    "order": "Psittaciformes",
                    "family": "Psittacidae",
                    "rank": "SPECIES",
                    "taxonomicStatus": "ACCEPTED",
                    "extinct": False,
                    "habitats": ["TERRESTRIAL"],
                },
            )
        )
        respx.get(f"{SPECIES_DETAIL_URL}/2479586/vernacularNames").mock(
            return_value=httpx.Response(
                200,
                json={"results": [{"vernacularName": "Ararinha-azul", "language": "por"}]},
            )
        )
        esp = await client.obter_especie(2479586)
        assert esp.nome_canonico == "Cyanopsitta spixii"
        assert esp.nome_popular == "Ararinha-azul"
        assert esp.classe == "Aves"


class TestBuscarOcorrencias:
    @pytest.mark.asyncio
    @respx.mock
    async def test_resolves_species_and_applies_bbox(self) -> None:
        respx.get(SPECIES_MATCH_URL).mock(
            return_value=httpx.Response(200, json={"usageKey": 5219426, "matchType": "EXACT"})
        )
        route = respx.get(OCCURRENCE_SEARCH_URL).mock(
            return_value=httpx.Response(
                200,
                json={
                    "count": 96776,
                    "results": [
                        {
                            "key": 6129956519,
                            "species": "Panthera onca",
                            "scientificName": "Panthera onca (Linnaeus, 1758)",
                            "class": "Mammalia",
                            "stateProvince": "Mato Grosso do Sul",
                            "countryCode": "BR",
                            "decimalLatitude": -20.061761,
                            "decimalLongitude": -56.797438,
                            "eventDate": "2026-01-04T15:31",
                            "year": 2026,
                            "basisOfRecord": "HUMAN_OBSERVATION",
                            "institutionCode": "iNaturalist",
                            "iucnRedListCategory": "NT",
                        }
                    ],
                },
            )
        )
        res = await client.buscar_ocorrencias(
            especie="Panthera onca",
            estado="Mato Grosso do Sul",
            ano="2026",
            bbox="-60,-23,-53,-17",
            limite=10,
        )
        assert res.total == 96776
        assert len(res.ocorrencias) == 1
        assert res.ocorrencias[0].categoria_iucn == "NT"
        assert res.ocorrencias[0].data_evento == "2026-01-04"

        req_url = str(route.calls[0].request.url)
        assert "country=BR" in req_url
        assert "taxonKey=5219426" in req_url
        assert "POLYGON" in req_url

    @pytest.mark.asyncio
    async def test_invalid_bbox_raises(self) -> None:
        with pytest.raises(ValueError, match="bbox inválido"):
            await client.buscar_ocorrencias(taxon_key=5219426, bbox="-50,-10,-60,0")

    @pytest.mark.asyncio
    @respx.mock
    async def test_unknown_species_returns_empty_instead_of_animalia(self) -> None:
        respx.get(SPECIES_MATCH_URL).mock(
            return_value=httpx.Response(
                200,
                json={
                    "usageKey": 1,
                    "scientificName": "Animalia",
                    "rank": "KINGDOM",
                    "matchType": "HIGHERRANK",
                },
            )
        )
        occ_route = respx.get(OCCURRENCE_SEARCH_URL).mock(
            return_value=httpx.Response(200, json={"count": 999999, "results": []})
        )
        res = await client.buscar_ocorrencias(especie="EspecieInexistenteXYZ")
        assert res.total == 0
        assert res.ocorrencias == []
        assert occ_route.call_count == 0
