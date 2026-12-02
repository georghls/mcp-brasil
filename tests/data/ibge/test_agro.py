"""Tests for IBGE SIDRA/PAM agricultural production (client & tools)."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest
import respx

from mcp_brasil.data.ibge import client, tools
from mcp_brasil.data.ibge.constants import AGREGADOS_URL
from mcp_brasil.data.ibge.schemas import ProducaoAgricola


def _mock_ctx() -> MagicMock:
    ctx = MagicMock()
    ctx.info = AsyncMock()
    ctx.warning = AsyncMock()
    return ctx


class TestResolverProdutoAgro:
    def test_resolves_friendly_alias_without_accents(self) -> None:
        codigo, nome = client.resolver_produto_agro("soja")
        assert codigo == 40124
        assert "Soja" in nome

        codigo_cafe, nome_cafe = client.resolver_produto_agro("Café")
        assert codigo_cafe == 40139
        assert "Café" in nome_cafe

    def test_resolves_numeric_sidra_code(self) -> None:
        codigo, nome = client.resolver_produto_agro("40122")
        assert codigo == 40122
        assert nome == "Milho (em grão)"

    def test_unknown_product_raises(self) -> None:
        with pytest.raises(ValueError, match="Produto agrícola não encontrado"):
            client.resolver_produto_agro("planta_inexistente_xyz")


class TestConsultarAgroClient:
    @pytest.mark.asyncio
    @respx.mock
    async def test_fetches_and_sorts_pam_5457(self) -> None:
        url = f"{AGREGADOS_URL}/5457/periodos/2023/variaveis/214"
        route = respx.get(url).mock(
            return_value=httpx.Response(
                200,
                json=[
                    {
                        "id": "214",
                        "resultados": [
                            {
                                "series": [
                                    {
                                        "localidade": {"id": "11", "nome": "Rondônia"},
                                        "serie": {"2023": "2131535"},
                                    },
                                    {
                                        "localidade": {"id": "51", "nome": "Mato Grosso"},
                                        "serie": {"2023": "45316890"},
                                    },
                                    {
                                        "localidade": {"id": "12", "nome": "Acre"},
                                        "serie": {"2023": "-"},
                                    },
                                ]
                            }
                        ],
                    }
                ],
            )
        )
        result = await client.consultar_agro(produto="soja", ano="2023", metrica="producao")
        assert len(result) == 3
        assert result[0].localidade_nome == "Mato Grosso"
        assert result[0].valor == 45316890.0
        assert result[1].localidade_nome == "Rondônia"
        assert result[2].valor is None

        req_url = str(route.calls[0].request.url)
        assert "localidades=N3" in req_url
        assert "classificacao=782" in req_url

    @pytest.mark.asyncio
    async def test_invalid_metric_raises(self) -> None:
        with pytest.raises(ValueError, match="Métrica inválida"):
            await client.consultar_agro(produto="soja", ano="2023", metrica="metrica_invalida")


class TestConsultarAgroTool:
    @pytest.mark.asyncio
    async def test_formats_ranking_table(self) -> None:
        mock_rows = [
            ProducaoAgricola(
                localidade_id="51",
                localidade_nome="Mato Grosso",
                produto="Soja (em grão)",
                ano="2023",
                metrica="producao",
                unidade="toneladas",
                valor=45316890.0,
                valor_bruto="45316890",
            )
        ]
        ctx = _mock_ctx()
        with patch(
            "mcp_brasil.data.ibge.client.consultar_agro",
            new_callable=AsyncMock,
            return_value=mock_rows,
        ):
            out = await tools.consultar_agro(ctx, produto="soja", ano="2023")
        assert "Mato Grosso" in out
        assert "45.316.890" in out
        assert "SIDRA Tabela 5457" in out

    @pytest.mark.asyncio
    async def test_listar_produtos_agro_filter(self) -> None:
        ctx = _mock_ctx()
        out = await tools.listar_produtos_agro(ctx, busca="cafe")
        assert "Café (em grão) Arábica" in out
        assert "40140" in out
