"""Unit tests for FUNAI tool functions (mocking client only)."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from mcp_brasil.data.funai import tools
from mcp_brasil.data.funai.schemas import (
    AldeiaIndigena,
    ResultadoAldeias,
    ResultadoTerrasIndigenas,
    TerraIndigena,
    TerraIndigenaDetalhe,
)

CLIENT_MODULE = "mcp_brasil.data.funai.client"


def _mock_ctx() -> MagicMock:
    ctx = MagicMock()
    ctx.info = AsyncMock()
    ctx.warning = AsyncMock()
    return ctx


class TestBuscarTerrasIndigenasTool:
    @pytest.mark.asyncio
    async def test_formats_table(self) -> None:
        mock_res = ResultadoTerrasIndigenas(
            total=136,
            terras=[
                TerraIndigena(
                    codigo=10901,
                    nome="Deni",
                    etnia="Dení",
                    municipios="Tapauá, Lábrea",
                    uf="AM",
                    area_ha=1531303.5,
                    fase="Regularizada",
                )
            ],
        )
        ctx = _mock_ctx()
        with patch(
            f"{CLIENT_MODULE}.buscar_terras_indigenas",
            new_callable=AsyncMock,
            return_value=mock_res,
        ):
            out = await tools.buscar_terras_indigenas(ctx, uf="AM")
        assert "Deni" in out
        assert "1.531.303,50" in out
        assert "136 registros" in out


class TestDetalharTerraIndigenaTool:
    @pytest.mark.asyncio
    async def test_formats_timeline(self) -> None:
        mock_ti = TerraIndigenaDetalhe(
            codigo=101,
            nome="Acapuri de Cima",
            etnia="Kokama",
            uf="AM",
            area_ha=18393.94,
            fase="Regularizada",
            data_homologada="2023-09-05",
            titulo_homologada="Decreto nº 11.689/2023",
        )
        ctx = _mock_ctx()
        with patch(
            f"{CLIENT_MODULE}.detalhar_terra_indigena",
            new_callable=AsyncMock,
            return_value=mock_ti,
        ):
            out = await tools.detalhar_terra_indigena("101", ctx)
        assert "Acapuri de Cima" in out
        assert "Decreto nº 11.689/2023" in out


class TestBuscarAldeiasTool:
    @pytest.mark.asyncio
    async def test_formats_aldeias_table(self) -> None:
        mock_res = ResultadoAldeias(
            total=1,
            aldeias=[
                AldeiaIndigena(
                    codigo=124,
                    nome="Paricá",
                    codigo_ti=33001,
                    municipio="Itacoatiara",
                    estado="Amazonas",
                    latitude=-3.1817,
                    longitude=-58.6906,
                )
            ],
        )
        ctx = _mock_ctx()
        with patch(
            f"{CLIENT_MODULE}.buscar_aldeias", new_callable=AsyncMock, return_value=mock_res
        ):
            out = await tools.buscar_aldeias(ctx, uf="AM")
        assert "Paricá" in out
        assert "Itacoatiara" in out
