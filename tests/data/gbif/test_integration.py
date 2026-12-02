"""Integration tests for the GBIF feature using fastmcp.Client."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest
from fastmcp import Client

from mcp_brasil.data.gbif.schemas import EspecieGbif
from mcp_brasil.data.gbif.server import mcp

CLIENT_MODULE = "mcp_brasil.data.gbif.client"


class TestGbifRegistration:
    @pytest.mark.asyncio
    async def test_all_tools_registered_with_docstrings(self) -> None:
        async with Client(mcp) as c:
            tool_list = await c.list_tools()
            names = {t.name for t in tool_list}
            assert {"buscar_especies", "obter_especie", "buscar_ocorrencias"}.issubset(names)
            for tool in tool_list:
                assert tool.description, f"Tool {tool.name} missing description"

    @pytest.mark.asyncio
    async def test_resources_and_prompt_registered(self) -> None:
        async with Client(mcp) as c:
            resources = await c.list_resources()
            uris = {str(r.uri) for r in resources}
            assert {"data://grupos-taxonomicos", "data://habitats"}.issubset(uris)

            prompts = await c.list_prompts()
            assert "levantamento_fauna" in {p.name for p in prompts}

    @pytest.mark.asyncio
    async def test_buscar_especies_e2e(self) -> None:
        mock_data = [
            EspecieGbif(
                key=2479586,
                nome_cientifico="Cyanopsitta spixii",
                nome_canonico="Cyanopsitta spixii",
                nome_popular="Ararinha-azul",
                classe="Aves",
            )
        ]
        with patch(
            f"{CLIENT_MODULE}.buscar_especies", new_callable=AsyncMock, return_value=mock_data
        ):
            async with Client(mcp) as c:
                result = await c.call_tool("buscar_especies", {"grupo": "aves"})
                assert "Ararinha-azul" in result.data
