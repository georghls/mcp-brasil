"""Unit tests for GBIF tool functions (mocking client only)."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from mcp_brasil.data.gbif import tools
from mcp_brasil.data.gbif.schemas import EspecieGbif, OcorrenciaGbif, ResultadoOcorrencias

CLIENT_MODULE = "mcp_brasil.data.gbif.client"


def _mock_ctx() -> MagicMock:
    ctx = MagicMock()
    ctx.info = AsyncMock()
    ctx.warning = AsyncMock()
    return ctx


class TestBuscarEspeciesTool:
    @pytest.mark.asyncio
    async def test_formats_species_table(self) -> None:
        mock_data = [
            EspecieGbif(
                key=5219426,
                nome_cientifico="Panthera onca (Linnaeus, 1758)",
                nome_canonico="Panthera onca",
                nome_popular="Onça-pintada",
                classe="Mammalia",
                familia="Felidae",
                extinta=False,
                habitats=["TERRESTRIAL"],
            )
        ]
        ctx = _mock_ctx()
        with patch(
            f"{CLIENT_MODULE}.buscar_especies", new_callable=AsyncMock, return_value=mock_data
        ):
            out = await tools.buscar_especies(ctx, nome="Panthera onca")
        assert "Panthera onca" in out
        assert "Onça-pintada" in out
        assert "5219426" in out
        assert "CC BY 4.0" in out

    @pytest.mark.asyncio
    async def test_empty_species(self) -> None:
        ctx = _mock_ctx()
        with patch(f"{CLIENT_MODULE}.buscar_especies", new_callable=AsyncMock, return_value=[]):
            out = await tools.buscar_especies(ctx, nome="inexistente")
        assert "Nenhuma espécie" in out


class TestBuscarOcorrenciasTool:
    @pytest.mark.asyncio
    async def test_formats_occurrences_table(self) -> None:
        mock_res = ResultadoOcorrencias(
            total=1200,
            ocorrencias=[
                OcorrenciaGbif(
                    key=1,
                    especie="Panthera onca",
                    classe="Mammalia",
                    estado="Amazonas",
                    latitude=-2.9628,
                    longitude=-59.83,
                    data_evento="2026-01-03",
                    categoria_iucn="NT",
                    instituicao="iNaturalist",
                )
            ],
        )
        ctx = _mock_ctx()
        with patch(
            f"{CLIENT_MODULE}.buscar_ocorrencias", new_callable=AsyncMock, return_value=mock_res
        ):
            out = await tools.buscar_ocorrencias(ctx, especie="Panthera onca")
        assert "1.200 registros totais" in out
        assert "Amazonas" in out
        assert "NT" in out
