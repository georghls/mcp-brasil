"""Tool functions for IBGE feature.

Ported from mcp-dadosbr/lib/tools/government.ts executeIBGE().
Extended with nomes, agregados, and pesquisas tools.

Rules (ADR-001):
    - tools.py NEVER makes HTTP directly — delegates to client.py
    - Returns formatted strings for LLM consumption
"""

from __future__ import annotations

from fastmcp import Context

from mcp_brasil._shared.formatting import format_number_br, markdown_table, truncate_list

from . import client
from .constants import (
    AGREGADOS_POPULARES,
    MALHAS_URL,
    PAM_ANO_PADRAO,
    PAM_DEFAULT_LIMIT,
    PAM_MAX_LIMIT,
    PAM_METRICAS,
    PAM_PRODUTOS,
)


async def listar_estados(ctx: Context) -> str:
    """Lista todos os 27 estados brasileiros com sigla, nome e região.

    Consulta dados geográficos do IBGE.
    Útil para obter siglas de UF, nomes de estados e suas regiões.

    Returns:
        Tabela com todos os estados brasileiros.
    """
    await ctx.info("Buscando estados brasileiros...")
    estados = await client.listar_estados()
    await ctx.info(f"{len(estados)} estados encontrados")
    rows = [(e.sigla, e.nome, e.regiao.nome) for e in estados]
    return markdown_table(["UF", "Nome", "Região"], rows)


async def buscar_municipios(uf: str, ctx: Context) -> str:
    """Busca todos os municípios de um estado pela sigla da UF.

    Retorna a lista de municípios com código IBGE e nome.
    O Brasil tem ~5.570 municípios distribuídos em 27 UFs.

    Args:
        uf: Sigla do estado com 2 letras (ex: SP, RJ, PI, BA).

    Returns:
        Lista de municípios do estado.
    """
    await ctx.info(f"Buscando municípios de {uf.upper()}...")
    municipios = await client.listar_municipios(uf)
    await ctx.info(f"{len(municipios)} municípios encontrados")
    items = [f"{m.id} — {m.nome}" for m in municipios]
    header = f"Municípios de {uf.upper()} ({len(municipios)} encontrados):\n\n"
    return header + truncate_list(items, max_items=100)


async def listar_regioes(ctx: Context) -> str:
    """Lista as 5 macro-regiões do Brasil.

    Regiões: Norte, Nordeste, Centro-Oeste, Sudeste, Sul.

    Returns:
        Tabela com as regiões brasileiras.
    """
    await ctx.info("Buscando regiões brasileiras...")
    regioes = await client.listar_regioes()
    rows = [(r.sigla, r.nome) for r in regioes]
    return markdown_table(["Sigla", "Região"], rows)


async def consultar_nome(nome: str, ctx: Context) -> str:
    """Consulta a frequência de um nome ao longo das décadas no Brasil.

    Dados do Censo Demográfico do IBGE. Mostra quantas pessoas
    foram registradas com esse nome em cada período de 10 anos
    (de 1930 até 2010).

    Args:
        nome: Nome a consultar (ex: João, Maria, Pedro).

    Returns:
        Evolução da frequência do nome por década.
    """
    await ctx.info(f"Consultando frequência do nome '{nome}'...")
    resultados = await client.consultar_nome(nome)
    if not resultados:
        return f"Nome '{nome}' não encontrado nos dados do IBGE."

    lines: list[str] = []
    for item in resultados:
        lines.append(f"Nome: {item.nome}")
        if item.sexo:
            lines.append(f"Sexo: {item.sexo}")
        rows = [(r.periodo, f"{r.frequencia:,}".replace(",", ".")) for r in item.res]
        lines.append(markdown_table(["Período", "Frequência"], rows))
        lines.append("")

    return "\n".join(lines)


async def ranking_nomes(
    ctx: Context, localidade: str | None = None, sexo: str | None = None
) -> str:
    """Mostra o ranking dos nomes mais populares do Brasil.

    Dados do Censo Demográfico do IBGE. Pode filtrar por estado
    ou município (usando o código IBGE) e por sexo.

    Args:
        localidade: Código IBGE do estado ou município (opcional).
                    Ex: "33" para RJ, "3550308" para São Paulo capital.
        sexo: Filtrar por sexo: "M" para masculino, "F" para feminino (opcional).

    Returns:
        Ranking dos nomes mais frequentes.
    """
    await ctx.info("Buscando ranking de nomes...")
    resultados = await client.ranking_nomes(localidade=localidade, sexo=sexo)
    if not resultados:
        return "Nenhum resultado encontrado para o ranking de nomes."

    lines: list[str] = []
    for item in resultados:
        rows = [(str(r.ranking), r.nome, f"{r.frequencia:,}".replace(",", ".")) for r in item.res]
        lines.append(markdown_table(["#", "Nome", "Frequência"], rows))

    return "\n".join(lines)


async def consultar_agregado(
    ctx: Context,
    indicador: str = "",
    agregado_id: int = 0,
    variavel_id: int = 0,
    nivel: str = "estado",
    localidade: str = "all",
    periodos: str = "-6",
) -> str:
    """Consulta dados agregados de pesquisas do IBGE.

    Permite acessar indicadores como população, PIB, PIB per capita,
    e área territorial por estado, município ou região.

    Para indicadores comuns, use o parâmetro 'indicador':
    - "populacao": População residente estimada
    - "pib": Produto Interno Bruto
    - "pib_per_capita": PIB per capita (apenas nível nacional)
    - "area_territorial": Área territorial em km²

    Para outros agregados, informe agregado_id e variavel_id diretamente.
    Use a tool listar_pesquisas() para descobrir IDs disponíveis.

    Args:
        indicador: Atalho para indicadores comuns
            (populacao, pib, pib_per_capita, area_territorial).
        agregado_id: ID do agregado IBGE (usado se indicador não informado).
        variavel_id: ID da variável dentro do agregado.
        nivel: Nível territorial: pais, regiao, estado, municipio.
        localidade: Código IBGE ou "all" para todas.
        periodos: Períodos a consultar ("-6" para últimos 6, "2020|2021", etc).

    Returns:
        Tabela com os dados do agregado.
    """
    if indicador and indicador in AGREGADOS_POPULARES:
        info = AGREGADOS_POPULARES[indicador]
        agregado_id = int(info["id"])
        variavel_id = int(info["variavel"])
        # PIB per capita (tabela 6784) só está disponível em nível nacional (N1)
        if indicador == "pib_per_capita" and nivel != "pais":
            nivel = "pais"
            localidade = "all"
            await ctx.warning(
                "PIB per capita só está disponível em nível nacional. Ajustando para nível 'pais'."
            )

    if not agregado_id or not variavel_id:
        indicadores_disponiveis = ", ".join(AGREGADOS_POPULARES.keys())
        return f"Informe 'indicador' ({indicadores_disponiveis}) ou 'agregado_id' + 'variavel_id'."

    await ctx.info(f"Consultando agregado {agregado_id}, variável {variavel_id}...")
    resultados = await client.consultar_agregado(
        agregado_id=agregado_id,
        variavel_id=variavel_id,
        nivel=nivel,
        localidade=localidade,
        periodos=periodos,
    )

    if not resultados:
        return "Nenhum dado encontrado para os parâmetros informados."

    rows = [(r.localidade_nome, r.valor or "—") for r in resultados]
    titulo = ""
    if indicador and indicador in AGREGADOS_POPULARES:
        titulo = f"{AGREGADOS_POPULARES[indicador]['descricao']}\n\n"

    return titulo + markdown_table(["Localidade", "Valor"], rows)


async def listar_pesquisas(ctx: Context) -> str:
    """Lista as pesquisas e agregados disponíveis no IBGE.

    Retorna os IDs de pesquisa e agregados que podem ser usados
    com a tool consultar_agregado(). Útil para descobrir quais
    dados estatísticos estão disponíveis.

    Returns:
        Lista de pesquisas com seus agregados.
    """
    await ctx.info("Listando pesquisas disponíveis no IBGE...")
    pesquisas = await client.listar_pesquisas()
    if not pesquisas:
        return "Nenhuma pesquisa encontrada."

    lines: list[str] = []
    for p in pesquisas[:30]:
        lines.append(f"**{p.get('id', '')}** — {p.get('nome', '')}")
        for ag in p.get("agregados", [])[:3]:
            lines.append(f"  - Agregado {ag.get('id', '')}: {ag.get('nome', '')}")

    if len(pesquisas) > 30:
        lines.append(f"\n... e mais {len(pesquisas) - 30} pesquisas.")

    return "\n".join(lines)


async def obter_malha(codigo: str, ctx: Context) -> str:
    """Obtém metadados geográficos de uma região do Brasil.

    Retorna centroide, área territorial, bounding box e URL para download
    do GeoJSON da malha. Aceita código IBGE de estado, município ou região.

    Args:
        codigo: Código IBGE da região (ex: "35" para SP, "3550308" para
                São Paulo capital, "3" para região Sudeste, "BR" para Brasil).

    Returns:
        Metadados geográficos da região.
    """
    await ctx.info(f"Buscando metadados geográficos para {codigo}...")
    meta = await client.buscar_malha_metadados(codigo)

    lines = [
        f"**Malha {meta.id}** — {meta.nivel_geografico}",
        f"- Centroide: {meta.centroide_lat:.4f}, {meta.centroide_lon:.4f}",
    ]

    if meta.area_km2:
        lines.append(f"- Área: {format_number_br(meta.area_km2, 2)} km²")

    if meta.bbox_min_lon is not None:
        lines.append(
            f"- Bounding box: ({meta.bbox_min_lat:.4f}, {meta.bbox_min_lon:.4f}) "
            f"a ({meta.bbox_max_lat:.4f}, {meta.bbox_max_lon:.4f})"
        )

    geojson_url = f"{MALHAS_URL}/{codigo}?formato=application/vnd.geo+json&resolucao=5"
    lines.append(f"- GeoJSON (baixa resolução): {geojson_url}")

    return "\n".join(lines)


async def buscar_cnae(ctx: Context, codigo: str | None = None) -> str:
    """Busca informações da CNAE (Classificação Nacional de Atividades Econômicas).

    Se um código é informado, retorna a hierarquia completa da subclasse
    (seção → divisão → grupo → classe → subclasse) com lista de atividades.
    Sem código, lista todas as 21 seções da CNAE.

    Útil para classificar empresas e entender atividades econômicas.

    Args:
        codigo: Código CNAE da subclasse (ex: "6201501" para desenvolvimento
                de software, "9430800" para defesa de direitos). Opcional.

    Returns:
        Hierarquia CNAE ou lista de seções.
    """
    if not codigo:
        await ctx.info("Listando seções CNAE...")
        secoes = await client.listar_cnae_secoes()
        rows = [(s.id, s.descricao.title()) for s in secoes]
        return "**Seções CNAE (21 categorias)**\n\n" + markdown_table(["Seção", "Descrição"], rows)

    await ctx.info(f"Buscando CNAE {codigo}...")
    cnae = await client.buscar_cnae_subclasse(codigo)

    lines = [
        f"**CNAE {cnae.id}** — {cnae.descricao.title()}",
        "",
        "**Hierarquia:**",
        f"- Seção {cnae.secao_id}: {cnae.secao_descricao.title()}",
        f"  - Divisão {cnae.divisao_id}: {cnae.divisao_descricao.title()}",
        f"    - Grupo {cnae.grupo_id}: {cnae.grupo_descricao.title()}",
        f"      - Classe {cnae.classe_id}: {cnae.classe_descricao.title()}",
    ]

    if cnae.atividades:
        lines.append("")
        lines.append(f"**Atividades ({len(cnae.atividades)}):**")
        for a in cnae.atividades[:15]:
            lines.append(f"- {a.strip().title()}")
        if len(cnae.atividades) > 15:
            lines.append(f"... e mais {len(cnae.atividades) - 15} atividades.")

    return "\n".join(lines)


async def consultar_agro(
    ctx: Context,
    produto: str,
    ano: str = PAM_ANO_PADRAO,
    metrica: str = "producao",
    nivel: str = "estado",
    localidade: str = "all",
    limite: int = PAM_DEFAULT_LIMIT,
) -> str:
    """Consulta dados da Produção Agrícola Municipal (PAM / IBGE SIDRA).

    Abstrai códigos de tabela, variáveis e classificações da tabela SIDRA 5457
    (lavouras temporárias e permanentes, série 1974–2025). Retorna ranking
    ordenado do maior para o menor produtor.

    Métricas disponíveis:
    - "area_plantada": Área plantada ou destinada à colheita (hectares)
    - "area_colhida": Área colhida (hectares)
    - "producao": Quantidade produzida (toneladas)
    - "rendimento": Rendimento médio da produção (kg/ha)
    - "valor": Valor da produção (mil reais)

    Args:
        produto: Nome amigável da cultura (ex: "soja", "milho", "cafe",
            "cana-de-acucar", "arroz", "feijao", "algodao", "total") ou código SIDRA.
        ano: Ano de referência ou especificação SIDRA (ex: "2024", "2022|2023", "-3").
        metrica: Indicador agrícola (padrão: "producao").
        nivel: Nível territorial: pais, regiao, estado, municipio (padrão: "estado").
        localidade: Código IBGE da localidade (ex: "51" para MT) ou "all".
        limite: Número máximo de linhas retornadas (padrão: 30, máximo: 100).

    Returns:
        Tabela Markdown com ranking de produção agrícola e resumo totalizado.
    """
    await ctx.info(f"Consultando IBGE PAM: produto='{produto}', ano={ano}, métrica={metrica}...")
    try:
        resultados = await client.consultar_agro(
            produto=produto,
            ano=ano,
            metrica=metrica,
            nivel=nivel,
            localidade=localidade,
        )
    except ValueError as exc:
        return f"Parâmetro inválido: {exc}"

    com_valor = [r for r in resultados if r.valor is not None]
    if not com_valor:
        return (
            f"Nenhum dado agrícola encontrado na PAM/IBGE para produto='{produto}', "
            f"ano='{ano}', nível='{nivel}', localidade='{localidade}'."
        )

    cap = max(1, min(limite, PAM_MAX_LIMIT))
    exibidos = com_valor[:cap]
    primeiro = exibidos[0]
    metrica_info = PAM_METRICAS[primeiro.metrica]
    nome_metrica = str(metrica_info["nome"])

    await ctx.info(
        f"{len(com_valor)} localidades com dados encontrados (exibindo {len(exibidos)})"
    )

    rows = [
        (
            str(idx),
            r.localidade_nome,
            r.ano,
            format_number_br(r.valor, 0 if r.valor.is_integer() else 2)
            if r.valor is not None
            else "—",
        )
        for idx, r in enumerate(exibidos, start=1)
    ]

    header = (
        f"**Produção Agrícola Municipal (IBGE/PAM)** — **{primeiro.produto}**\n"
        f"- Indicador: {nome_metrica} ({primeiro.unidade})\n"
        f"- Período: {ano} | Nível: {nivel} | Localidades com registro: {len(com_valor)}\n\n"
    )
    table = markdown_table(["#", "Localidade", "Ano", f"Valor ({primeiro.unidade})"], rows)
    extra = (
        f"\n\n_Exibindo top {len(exibidos)} de {len(com_valor)} localidades._"
        if len(com_valor) > len(exibidos)
        else ""
    )
    footer = "\n\nFonte: IBGE — Produção Agrícola Municipal (SIDRA Tabela 5457, dados abertos)."
    return header + table + extra + footer


async def listar_produtos_agro(ctx: Context, busca: str | None = None) -> str:
    """Lista os 86 produtos agrícolas disponíveis na PAM/IBGE (SIDRA Tabela 5457).

    Útil para descobrir culturas temporárias e permanentes aceitas pela tool
    ``consultar_agro()``.

    Args:
        busca: Termo opcional para filtrar produtos (ex: "cafe", "algodao", "milho").

    Returns:
        Tabela Markdown com códigos SIDRA e nomes oficiais dos produtos.
    """
    await ctx.info("Listando produtos agrícolas da PAM/IBGE...")
    termo = client._normalize_text(busca) if busca else ""
    itens = [
        (str(cod), nome)
        for cod, nome in sorted(PAM_PRODUTOS.items(), key=lambda kv: kv[1])
        if not termo or termo in client._normalize_text(nome)
    ]

    if not itens:
        return f"Nenhum produto agrícola encontrado para o filtro '{busca}'."

    header = f"**Produtos agrícolas PAM/IBGE (Tabela 5457)** — {len(itens)} encontrados:\n\n"
    return header + markdown_table(["Código SIDRA", "Produto"], itens)
