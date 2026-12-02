"""Tool functions for the GBIF feature.

Rules (ADR-001):
    - tools.py NEVER makes HTTP directly — delegates to client.py
    - Returns formatted strings for LLM consumption
"""

from __future__ import annotations

from fastmcp import Context

from mcp_brasil._shared.formatting import format_number_br, markdown_table

from . import client
from .constants import DEFAULT_COUNTRY, DEFAULT_LIMIT


async def buscar_especies(
    ctx: Context,
    nome: str | None = None,
    grupo: str | None = None,
    habitat: str | None = None,
    extinta: bool | None = None,
    limite: int = DEFAULT_LIMIT,
) -> str:
    """Busca espécies animais na taxonomia oficial do GBIF (Backbone Taxonomy).

    Permite consultar animais atuais ou extintos, filtrar por grupo taxonômico
    (aves, mamíferos, répteis, anfíbios, peixes, insetos etc.) e por habitat
    (terrestre, marinho ou água doce).

    Args:
        nome: Nome científico ou popular (ex: "Panthera onca", "Cyanopsitta"). Opcional.
        grupo: Grupo taxonômico (aves, mamiferos, repteis, anfibios, peixes,
            insetos, aracnideos, moluscos, crustaceos, animais). Opcional.
        habitat: Filtro de habitat: terrestre, marinho, agua_doce. Opcional.
        extinta: True para espécies extintas, False para atuais, None para todas.
        limite: Número máximo de espécies retornadas (padrão: 20, máximo: 100).

    Returns:
        Tabela Markdown com espécies encontradas e seus taxonKeys no GBIF.
    """
    await ctx.info(f"Buscando espécies no GBIF (nome={nome}, grupo={grupo}, habitat={habitat})...")
    try:
        especies = await client.buscar_especies(
            nome=nome,
            grupo=grupo,
            habitat=habitat,
            extinta=extinta,
            limite=limite,
        )
    except ValueError as exc:
        return f"Parâmetro inválido: {exc}"

    if not especies:
        return "Nenhuma espécie encontrada no GBIF para os filtros informados."

    await ctx.info(f"{len(especies)} espécies encontradas")

    rows = [
        (
            str(e.key),
            e.nome_canonico or e.nome_cientifico,
            e.nome_popular or "—",
            e.classe or "—",
            e.familia or "—",
            "Sim" if e.extinta is True else ("Não" if e.extinta is False else "—"),
            ", ".join(e.habitats) if e.habitats else "—",
        )
        for e in especies
    ]

    header = f"**Espécies no GBIF** ({len(especies)} resultados):\n\n"
    table = markdown_table(
        ["TaxonKey", "Espécie", "Nome Popular", "Classe", "Família", "Extinta", "Habitat"],
        rows,
    )
    footer = (
        "\n\nDica: use o `TaxonKey` em `gbif_buscar_ocorrencias(taxon_key=...)` para mapear "
        "registros no Brasil.\nFonte: GBIF Backbone Taxonomy (https://www.gbif.org, CC BY 4.0)."
    )
    return header + table + footer


async def obter_especie(taxon_key: int, ctx: Context) -> str:
    """Obtém ficha taxonômica detalhada de uma espécie pelo TaxonKey do GBIF.

    Args:
        taxon_key: Identificador numérico da espécie na GBIF Backbone Taxonomy
            (ex: 5219426 para Panthera onca).

    Returns:
        Resumo estruturado com hierarquia taxonômica, nome popular e habitat.
    """
    await ctx.info(f"Consultando ficha da espécie GBIF taxon_key={taxon_key}...")
    esp = await client.obter_especie(taxon_key)

    ext_label = "Sim" if esp.extinta is True else ("Não" if esp.extinta is False else "Não inf.")
    lines = [
        f"**{esp.nome_canonico or esp.nome_cientifico}** (GBIF TaxonKey: `{esp.key}`)",
        f"- Nome científico completo: {esp.nome_cientifico}",
        f"- Nome popular: {esp.nome_popular or '—'}",
        f"- Status taxonômico: {esp.status_taxonomico or '—'} | Rank: {esp.rank or '—'}",
        f"- Hierarquia: {esp.reino} → {esp.filo} → {esp.classe} → {esp.ordem} → {esp.familia}",
        f"- Extinta: {ext_label}",
        f"- Habitats: {', '.join(esp.habitats) if esp.habitats else '—'}",
        f"- URL oficial: https://www.gbif.org/species/{esp.key}",
        "",
        "Fonte: GBIF Backbone Taxonomy (CC BY 4.0).",
    ]
    return "\n".join(lines)


async def buscar_ocorrencias(
    ctx: Context,
    especie: str | None = None,
    taxon_key: int | None = None,
    grupo: str | None = None,
    estado: str | None = None,
    country: str = DEFAULT_COUNTRY,
    ano: str | None = None,
    bbox: str | None = None,
    limite: int = DEFAULT_LIMIT,
) -> str:
    """Busca ocorrências georreferenciadas de fauna no Brasil via GBIF.

    Retorna registros pontuais com coordenadas (lat/lon), estado, data, categoria
    IUCN e instituição publicadora, respeitando paginação da API (máx. 100).

    Args:
        especie: Nome científico (ex: "Panthera onca", "Cyanopsitta spixii"). Opcional.
        taxon_key: TaxonKey do GBIF (opcional; tem precedência sobre especie).
        grupo: Grupo taxonômico (aves, mamiferos, repteis etc.). Opcional.
        estado: Nome do estado (ex: "Amazonas", "Mato Grosso do Sul"). Opcional.
        country: Código ISO-2 do país (padrão: "BR").
        ano: Ano ("2025") ou intervalo ("2020,2025"). Opcional.
        bbox: Recorte espacial "min_lon,min_lat,max_lon,max_lat" (WGS84). Opcional.
        limite: Número máximo de registros (padrão: 20, máximo: 100).

    Returns:
        Tabela Markdown com ocorrências georreferenciadas e contagem total no GBIF.
    """
    await ctx.info(
        f"Buscando ocorrências no GBIF (especie={especie}, taxon_key={taxon_key}, "
        f"country={country}, estado={estado})..."
    )
    try:
        res = await client.buscar_ocorrencias(
            especie=especie,
            taxon_key=taxon_key,
            grupo=grupo,
            estado=estado,
            country=country,
            ano=ano,
            bbox=bbox,
            limite=limite,
        )
    except ValueError as exc:
        return f"Parâmetro inválido: {exc}"

    if not res.ocorrencias:
        return "Nenhuma ocorrência de fauna encontrada no GBIF para os filtros informados."

    await ctx.info(f"{len(res.ocorrencias)} ocorrências exibidas (total no GBIF: {res.total})")

    rows = [
        (
            o.especie or o.nome_cientifico,
            o.classe or "—",
            o.estado or "—",
            f"{o.latitude:.4f}" if o.latitude is not None else "—",
            f"{o.longitude:.4f}" if o.longitude is not None else "—",
            o.data_evento or (str(o.ano) if o.ano else "—"),
            o.categoria_iucn or "—",
            o.instituicao or o.base_registro or "—",
        )
        for o in res.ocorrencias
    ]

    total_fmt = format_number_br(float(res.total), 0)
    header = (
        f"**Ocorrências de fauna no GBIF ({country.upper()})** — "
        f"exibindo {len(res.ocorrencias)} de {total_fmt} registros totais:\n\n"
    )
    table = markdown_table(
        ["Espécie", "Classe", "Estado", "Lat", "Lon", "Data", "IUCN", "Instituição"],
        rows,
    )
    footer = "\n\nFonte: GBIF Occurrence API (https://www.gbif.org, CC0 / CC BY 4.0)."
    return header + table + footer
