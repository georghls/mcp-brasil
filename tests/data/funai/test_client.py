"""HTTP mock tests for the FUNAI WFS client."""

from __future__ import annotations

import httpx
import pytest
import respx

from mcp_brasil.data.funai import client
from mcp_brasil.data.funai.constants import FUNAI_WFS_URL


class TestBuscarTerrasIndigenas:
    @pytest.mark.asyncio
    @respx.mock
    async def test_fetches_and_parses_wfs_geojson(self) -> None:
        route = respx.get(FUNAI_WFS_URL).mock(
            return_value=httpx.Response(
                200,
                json={
                    "type": "FeatureCollection",
                    "totalFeatures": 136,
                    "features": [
                        {
                            "id": "tis_poligonais.1",
                            "properties": {
                                "terrai_codigo": 10901,
                                "terrai_nome": "Deni",
                                "etnia_nome": "Dení",
                                "municipio_nome": "Tapauá,Lábrea",
                                "uf_sigla": "AM",
                                "superficie_perimetro_ha": 1531303.5,
                                "fase_ti": "Regularizada",
                                "modalidade_ti": "Tradicionalmente ocupada",
                                "cr": "COORDENACAO REGIONAL MÉDIO PURUS",
                                "faixa_fronteira": "Não",
                                "data_atualizacao": "05/09/2023",
                            },
                        }
                    ],
                },
            )
        )
        res = await client.buscar_terras_indigenas(
            uf="am",
            situacao="Regularizada",
            bbox="-65,-5,-55,2",
            limite=10,
        )
        assert res.total == 136
        assert len(res.terras) == 1
        assert res.terras[0].nome == "Deni"
        assert res.terras[0].area_ha == 1531303.5
        assert res.terras[0].uf == "AM"

        req_url = str(route.calls[0].request.url)
        assert "Funai%3Atis_poligonais" in req_url or "Funai:tis_poligonais" in req_url
        assert "EPSG%3A4326" in req_url or "EPSG:4326" in req_url

    @pytest.mark.asyncio
    async def test_invalid_bbox_raises(self) -> None:
        with pytest.raises(ValueError, match="bbox inválido"):
            await client.buscar_terras_indigenas(bbox="-50,0,-60,5")


class TestDetalharTerraIndigena:
    @pytest.mark.asyncio
    @respx.mock
    async def test_fetches_portarias_by_code(self) -> None:
        respx.get(FUNAI_WFS_URL).mock(
            return_value=httpx.Response(
                200,
                json={
                    "type": "FeatureCollection",
                    "totalFeatures": 1,
                    "features": [
                        {
                            "id": "tis_poligonais_portarias.1",
                            "properties": {
                                "terrai_codigo": 101,
                                "terrai_nome": "Acapuri de Cima",
                                "etnia_nome": "Kokama",
                                "municipio_nome": "Fonte Boa",
                                "uf_sigla": "AM",
                                "superficie_perimetro_ha": 18393.94,
                                "fase_ti": "Regularizada",
                                "modalidade_ti": "Tradicionalmente ocupada",
                                "cr": "CR-AS",
                                "faixa_fronteira": "Não",
                                "data_homologada": "2023-09-05Z",
                                "tit_homologada": "Decreto nº 11.689, de 05 de setembro de 2023",
                                "data_regularizada": "2023-11-07Z",
                                "tit_regularizada": "Matrícula nº 105",
                            },
                        }
                    ],
                },
            )
        )
        ti = await client.detalhar_terra_indigena("101")
        assert ti is not None
        assert ti.nome == "Acapuri de Cima"
        assert ti.data_homologada == "2023-09-05"
        assert "Decreto nº 11.689" in ti.titulo_homologada


class TestBuscarAldeias:
    @pytest.mark.asyncio
    @respx.mock
    async def test_maps_uf_sigla_to_full_state_name(self) -> None:
        route = respx.get(FUNAI_WFS_URL).mock(
            return_value=httpx.Response(
                200,
                json={
                    "type": "FeatureCollection",
                    "totalFeatures": 1138,
                    "features": [
                        {
                            "id": "aldeias_pontos.1",
                            "properties": {
                                "cod_aldeia": 124,
                                "nome_aldeia": "Paricá",
                                "cod_ti": 33001,
                                "nommunic": "Itacoatiara",
                                "nomuf": "Amazonas",
                                "nome_cr": "CR MANAUS",
                                "flag_ativo": "A",
                                "coord_lat": -3.1817,
                                "coord_long": -58.6906,
                            },
                        }
                    ],
                },
            )
        )
        res = await client.buscar_aldeias(uf="AM", limite=5)
        assert res.total == 1138
        assert len(res.aldeias) == 1
        assert res.aldeias[0].nome == "Paricá"
        assert res.aldeias[0].ativa is True

        req_url = str(route.calls[0].request.url)
        assert "Amazonas" in req_url


class TestTlsVerify:
    def test_tls_verify_env_resolution(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv("MCP_BRASIL_FUNAI_CA_BUNDLE", raising=False)
        monkeypatch.delenv("MCP_BRASIL_FUNAI_VERIFY_SSL", raising=False)
        assert client._get_tls_verify() is True

        monkeypatch.setenv("MCP_BRASIL_FUNAI_VERIFY_SSL", "false")
        assert client._get_tls_verify() is False

        monkeypatch.setenv("MCP_BRASIL_FUNAI_CA_BUNDLE", "/etc/ssl/icp-brasil.pem")
        assert client._get_tls_verify() == "/etc/ssl/icp-brasil.pem"
