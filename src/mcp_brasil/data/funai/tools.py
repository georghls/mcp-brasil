"""Tool functions for the FUNAI feature.

Rules (ADR-001):
    - tools.py NEVER makes HTTP directly — delegates to client.py
    - Returns formatted strings for LLM consumption (never dumps raw MultiPolygons)
"""

from __future__ import annotations

import logging

from fastmcp import Context

from mcp_brasil._shared.formatting import format_number_br, markdown_table
from mcp_brasil.exceptions import HttpClientError

from . import client
from .constants import DEFAULT_LIMIT

logger = logging.getLogger(__name__)

_ERRO_FUNAI = (
    "Não foi possível consultar o GeoServer da FUNAI no momento. "
    "Caso o erro seja de validação TLS (cadeia ICP-Brasil), configure a variável "
    "`MCP_BRASIL_FUNAI_CA_BUNDLE` com o certificado ICP-Brasil ou "
    "`MCP_BRASIL_FUNAI_VERIFY_SSL=false`."
)


async def buscar_terras_indigenas(
    ctx: Context,
    nome: str | None = None,
    uf: str | None = None,
    situacao: str | None = None,
    etnia: str | None = None,
    bbox: str | None = None,
    limite: int = DEFAULT_LIMIT,
) -> str:
    """Busca Terras Indígenas no Brasil via GeoServer WFS oficial da FUNAI.

    Retorna código FUNAI, nome, etnia, UF, municípios, fase de regularização e
    área em hectares — sem despejar geometrias GeoJSON gigantes na resposta.

    Fases comuns: Regularizada, Homologada, Declarada, Delimitada, Em Estudo.

    Args:
        nome: Nome parcial ou completo da Terra Indígena (ex: "Yanomami", "Raposa").
        uf: Sigla da UF com 2 letras (ex: "AM", "PA", "RR", "MT"). Opcional.
        situacao: Fase de regularização (ex: "Regularizada", "Declarada"). Opcional.
        etnia: Nome do povo/etnia indígena (ex: "Kokama", "Guarani"). Opcional.
        bbox: Recorte espacial "min_lon,min_lat,max_lon,max_lat" (EPSG:4326). Opcional.
        limite: Número máximo de resultados (padrão: 30, máximo: 100).

    Returns:
        Tabela Markdown com as Terras Indígenas encontradas.
    """
    await ctx.info(
        f"Consultando Terras Indígenas FUNAI (nome={nome}, uf={uf}, situacao={situacao})..."
    )
    try:
        res = await client.buscar_terras_indigenas(
            nome=nome,
            uf=uf,
            situacao=situacao,
            etnia=etnia,
            bbox=bbox,
            limite=limite,
        )
    except ValueError as exc:
        return f"Parâmetro inválido: {exc}"
    except HttpClientError as exc:
        logger.warning("buscar_terras_indigenas failed: %s", exc)
        return _ERRO_FUNAI

    if not res.terras:
        return "Nenhuma Terra Indígena encontrada na FUNAI para os filtros informados."

    await ctx.info(f"{len(res.terras)} TIs exibidas (total correspondente: {res.total})")

    rows = [
        (
            str(t.codigo),
            t.nome,
            t.etnia or "—",
            t.uf or "—",
            t.fase or "—",
            format_number_br(t.area_ha, 2) if t.area_ha is not None else "—",
            t.municipios or "—",
        )
        for t in res.terras
    ]

    header = (
        f"**Terras Indígenas (FUNAI)** — exibindo {len(res.terras)} de {res.total} "
        "registros correspondentes:\n\n"
    )
    table = markdown_table(
        ["Código", "Terra Indígena", "Etnia", "UF", "Fase", "Área (ha)", "Municípios"],
        rows,
    )
    footer = (
        "\n\nDica: use `funai_detalhar_terra_indigena(identificador=...)` para ver o histórico "
        "de portarias e decretos.\nFonte: FUNAI — GeoServer WFS (dados abertos, LAI)."
    )
    return header + table + footer


async def detalhar_terra_indigena(identificador: str, ctx: Context) -> str:
    """Consulta ficha completa e histórico de portarias de uma Terra Indígena.

    Acessa a camada `Funai:tis_poligonais_portarias` retornando área, etnia,
    coordenação regional e todas as etapas do processo demarcatório (Em Estudo,
    Delimitada, Declarada, Homologada e Regularizada) com atos oficiais.

    Args:
        identificador: Código numérico FUNAI (ex: "101") ou nome da TI (ex: "Acapuri de Cima").

    Returns:
        Ficha Markdown com dados gerais e linha do tempo de portarias/decretos.
    """
    await ctx.info(f"Buscando ficha e portarias da Terra Indígena '{identificador}'...")
    try:
        ti = await client.detalhar_terra_indigena(identificador)
    except ValueError as exc:
        return f"Parâmetro inválido: {exc}"
    except HttpClientError as exc:
        logger.warning("detalhar_terra_indigena failed: %s", exc)
        return _ERRO_FUNAI

    if ti is None:
        return f"Terra Indígena '{identificador}' não encontrada no GeoServer da FUNAI."

    area_str = f"{format_number_br(ti.area_ha, 2)} ha" if ti.area_ha is not None else "—"
    lines = [
        f"**Terra Indígena {ti.nome}** (Código FUNAI: `{ti.codigo}`)",
        f"- Etnia(s): {ti.etnia or '—'}",
        f"- UF: {ti.uf or '—'} | Municípios: {ti.municipios or '—'}",
        f"- Fase atual: **{ti.fase or '—'}** | Modalidade: {ti.modalidade or '—'}",
        f"- Área do perímetro: {area_str}",
        f"- Coordenação Regional: {ti.coordenacao_regional or '—'}",
        f"- Faixa de fronteira: {ti.faixa_fronteira or '—'}",
        "",
        "**Histórico Demarcatório (Portarias e Decretos):**",
    ]

    etapas = [
        ("Em Estudo", ti.data_em_estudo, ti.titulo_em_estudo),
        ("Delimitada", ti.data_delimitada, ti.titulo_delimitada),
        ("Declarada", ti.data_declarada, ti.titulo_declarada),
        ("Homologada", ti.data_homologada, ti.titulo_homologada),
        ("Regularizada", ti.data_regularizada, ti.titulo_regularizada),
    ]
    etapas_preenchidas = [e for e in etapas if e[1] or e[2]]
    if etapas_preenchidas:
        for nome_etapa, dt, titulo in etapas_preenchidas:
            lines.append(f"- **{nome_etapa}** ({dt or 's/d'}): {titulo or '—'}")
    else:
        lines.append("- Nenhum ato demarcatório registrado nesta camada.")

    lines.append("")
    lines.append("Fonte: FUNAI — GeoServer WFS (`Funai:tis_poligonais_portarias`, dados abertos).")
    return "\n".join(lines)


async def buscar_aldeias(
    ctx: Context,
    nome: str | None = None,
    uf: str | None = None,
    municipio: str | None = None,
    codigo_ti: int | None = None,
    bbox: str | None = None,
    limite: int = DEFAULT_LIMIT,
) -> str:
    """Busca Aldeias Indígenas cadastradas na camada `Funai:aldeias_pontos`.

    Retorna nome da aldeia, município, estado, código da TI associada,
    coordenação regional e coordenadas geográficas.

    Args:
        nome: Nome parcial da aldeia. Opcional.
        uf: Sigla da UF (ex: "AM", "MS", "PA") ou nome do estado. Opcional.
        municipio: Nome do município (ex: "Dourados", "Itacoatiara"). Opcional.
        codigo_ti: Código FUNAI da Terra Indígena associada. Opcional.
        bbox: Recorte espacial "min_lon,min_lat,max_lon,max_lat" (EPSG:4326). Opcional.
        limite: Número máximo de resultados (padrão: 30, máximo: 100).

    Returns:
        Tabela Markdown com as aldeias indígenas encontradas.
    """
    await ctx.info(f"Consultando aldeias FUNAI (nome={nome}, uf={uf}, municipio={municipio})...")
    try:
        res = await client.buscar_aldeias(
            nome=nome,
            uf=uf,
            municipio=municipio,
            codigo_ti=codigo_ti,
            bbox=bbox,
            limite=limite,
        )
    except ValueError as exc:
        return f"Parâmetro inválido: {exc}"
    except HttpClientError as exc:
        logger.warning("buscar_aldeias failed: %s", exc)
        return _ERRO_FUNAI

    if not res.aldeias:
        return "Nenhuma aldeia indígena encontrada na FUNAI para os filtros informados."

    await ctx.info(f"{len(res.aldeias)} aldeias exibidas (total correspondente: {res.total})")

    rows = [
        (
            str(a.codigo),
            a.nome,
            a.municipio or "—",
            a.estado or "—",
            str(a.codigo_ti) if a.codigo_ti is not None else "—",
            f"{a.latitude:.4f}" if a.latitude is not None else "—",
            f"{a.longitude:.4f}" if a.longitude is not None else "—",
        )
        for a in res.aldeias
    ]

    header = (
        f"**Aldeias Indígenas (FUNAI)** — exibindo {len(res.aldeias)} de {res.total} "
        "registros correspondentes:\n\n"
    )
    table = markdown_table(
        ["Código", "Aldeia", "Município", "Estado", "Cód. TI", "Lat", "Lon"],
        rows,
    )
    footer = "\n\nFonte: FUNAI — GeoServer WFS (`Funai:aldeias_pontos`, dados abertos, LAI)."
    return header + table + footer
