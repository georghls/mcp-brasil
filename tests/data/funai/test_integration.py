"""Integration tests for the FUNAI feature using fastmcp.Client."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest
from fastmcp import Client

from mcp_brasil.data.funai.schemas import ResultadoTerrasIndigenas, TerraIndigena
from mcp_brasil.data.funai.server import mcp

CLIENT_MODULE = "mcp_brasil.data.funai.client"


class TestFunaiRegistration:
    @pytest.mark.asyncio
    async def test_all_tools_registered_with_docstrings(self) -> None:
        async with Client(mcp) as c:
            tool_list = await c.list_tools()
            names = {t.name for t in tool_list}
            expected = {"buscar_terras_indigenas", "detalhar_terra_indigena", "buscar_aldeias"}
            assert expected.issubset(names)
            for tool in tool_list:
                assert tool.description, f"Tool {tool.name} missing description"

    @pytest.mark.asyncio
    async def test_resources_and_prompt_registered(self) -> None:
        async with Client(mcp) as c:
            resources = await c.list_resources()
            uris = {str(r.uri) for r in resources}
            assert {"data://fases-regularizacao", "data://camadas-geoserver"}.issubset(uris)

            prompts = await c.list_prompts()
            assert "panorama_terras_indigenas" in {p.name for p in prompts}

    @pytest.mark.asyncio
    async def test_buscar_terras_indigenas_e2e(self) -> None:
        mock_res = ResultadoTerrasIndigenas(
            total=1,
            terras=[
                TerraIndigena(
                    codigo=101,
                    nome="Acapuri de Cima",
                    etnia="Kokama",
                    uf="AM",
                    fase="Regularizada",
                    area_ha=18393.94,
                )
            ],
        )
        with patch(
            f"{CLIENT_MODULE}.buscar_terras_indigenas",
            new_callable=AsyncMock,
            return_value=mock_res,
        ):
            async with Client(mcp) as c:
                result = await c.call_tool("buscar_terras_indigenas", {"uf": "AM"})
                assert "Acapuri de Cima" in result.data
