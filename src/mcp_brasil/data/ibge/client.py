"""HTTP client for the IBGE API.

Ported from mcp-dadosbr/lib/tools/government.ts (executeIBGE function).
Extended with nomes and agregados endpoints.

Endpoints:
    - /v1/localidades/estados           → listar_estados
    - /v1/localidades/estados/{uf}/municipios → listar_municipios
    - /v1/localidades/regioes           → listar_regioes
    - /v2/censos/nomes/{nome}           → consultar_nome
    - /v2/censos/nomes/ranking          → ranking_nomes
    - /v3/agregados/{id}/periodos/...   → consultar_agregado
"""

from __future__ import annotations

import unicodedata
from typing import Any

from mcp_brasil._shared.http_client import http_get

from .constants import (
    AGREGADOS_URL,
    CNAE_URL,
    LOCALIDADES_URL,
    MALHAS_URL,
    NIVEIS_TERRITORIAIS,
    NOMES_URL,
    PAM_AGREGADO_ID,
    PAM_CLASSIFICACAO_PRODUTO,
    PAM_METRICAS,
    PAM_PRODUTOS,
    PAM_PRODUTOS_ALIASES,
)
from .schemas import (
    AgregadoValor,
    CnaeSecao,
    CnaeSubclasse,
    Estado,
    MalhaMetadados,
    Municipio,
    NomeConsulta,
    ProducaoAgricola,
    RankingResult,
    Regiao,
)


async def listar_estados() -> list[Estado]:
    """Fetch all 27 Brazilian states ordered by name.

    Ref: mcp-dadosbr executeIBGE("estados")
    """
    data = await http_get(f"{LOCALIDADES_URL}/estados", params={"orderBy": "nome"})
    return [
        Estado(
            id=e["id"],
            sigla=e["sigla"],
            nome=e["nome"],
            regiao=Regiao(**e["regiao"]),
        )
        for e in data
    ]


async def listar_municipios(uf: str) -> list[Municipio]:
    """Fetch municipalities for a given state.

    Ref: mcp-dadosbr executeIBGE("municipios_por_uf")

    Args:
        uf: 2-letter state code (e.g. "SP", "PI").
    """
    data = await http_get(
        f"{LOCALIDADES_URL}/estados/{uf.upper()}/municipios",
        params={"orderBy": "nome"},
    )
    return [Municipio(id=m["id"], nome=m["nome"]) for m in data]


async def listar_regioes() -> list[Regiao]:
    """Fetch the 5 Brazilian macro-regions.

    Ref: mcp-dadosbr executeIBGE("regioes")
    """
    data = await http_get(f"{LOCALIDADES_URL}/regioes")
    return [Regiao(**r) for r in data]


async def consultar_nome(nome: str) -> list[NomeConsulta]:
    """Fetch frequency over decades for a given name.

    API: GET /v2/censos/nomes/{nome}

    Args:
        nome: Name to query (e.g. "João").
    """
    data = await http_get(f"{NOMES_URL}/{nome}")
    return [NomeConsulta(**item) for item in data]


async def ranking_nomes(
    localidade: str | None = None,
    sexo: str | None = None,
) -> list[RankingResult]:
    """Fetch name ranking (top names in Brazil or in a locality).

    API: GET /v2/censos/nomes/ranking

    Args:
        localidade: IBGE code of state/municipality (optional).
        sexo: "M" or "F" to filter by gender (optional).
    """
    params: dict[str, str] = {}
    if localidade:
        params["localidade"] = localidade
    if sexo:
        params["sexo"] = sexo.upper()

    data = await http_get(f"{NOMES_URL}/ranking", params=params or None)
    return [RankingResult(**item) for item in data]


async def consultar_agregado(
    agregado_id: int,
    variavel_id: int,
    nivel: str = "estado",
    localidade: str = "all",
    periodos: str = "-6",
) -> list[AgregadoValor]:
    """Fetch aggregated data from IBGE (population, GDP, etc).

    API: GET /v3/agregados/{id}/periodos/{periodos}/variaveis/{variavel}

    Args:
        agregado_id: Aggregate research ID.
        variavel_id: Variable ID within the aggregate.
        nivel: Territorial level (pais, regiao, estado, municipio).
        localidade: Locality code or "all".
        periodos: Period spec (e.g. "-6" for last 6, "2020|2021", etc).
    """
    nivel_codigo = NIVEIS_TERRITORIAIS.get(nivel, "N3")
    localidades_param = f"{nivel_codigo}[{localidade}]"

    url = f"{AGREGADOS_URL}/{agregado_id}/periodos/{periodos}/variaveis/{variavel_id}"
    params = {"localidades": localidades_param}

    data: list[dict[str, Any]] = await http_get(url, params=params)

    resultados: list[AgregadoValor] = []
    for variavel in data:
        for resultado in variavel.get("resultados", []):
            for serie in resultado.get("series", []):
                loc = serie.get("localidade", {})
                for _periodo, valor in serie.get("serie", {}).items():
                    resultados.append(
                        AgregadoValor(
                            localidade_id=str(loc.get("id", "")),
                            localidade_nome=loc.get("nome", ""),
                            valor=valor,
                        )
                    )

    return resultados


async def listar_pesquisas() -> list[dict[str, Any]]:
    """Fetch list of available IBGE research/aggregates.

    API: GET /v3/agregados
    Returns top-level research IDs with their aggregate sub-IDs.
    """
    data: list[dict[str, Any]] = await http_get(AGREGADOS_URL)
    return data


def _malha_tipo(codigo: str) -> str:
    """Infer geographic entity type from IBGE code for the malha API path."""
    codigo = codigo.strip().upper()
    if codigo == "BR":
        return "paises"
    if len(codigo) == 1:
        return "regioes"
    if len(codigo) == 2:
        return "estados"
    return "municipios"


async def buscar_malha_metadados(codigo: str) -> MalhaMetadados:
    """Fetch geographic metadata for a region (state, municipality, etc).

    API: GET /v3/malhas/{tipo}/{codigo}/metadados

    Args:
        codigo: IBGE code (e.g. "35" for SP, "3550308" for São Paulo city).
    """
    tipo = _malha_tipo(codigo)
    raw: list[dict[str, Any]] = await http_get(f"{MALHAS_URL}/{tipo}/{codigo}/metadados")
    item: dict[str, Any] = raw[0] if isinstance(raw, list) and raw else raw  # type: ignore[assignment]

    centroide = item.get("centroide", {})
    bbox = item.get("regiao-limitrofe", [{}] * 2)
    area = item.get("area", {})

    return MalhaMetadados(
        id=str(item.get("id", codigo)),
        nivel_geografico=item.get("nivel-geografico", "Desconhecido"),
        centroide_lat=centroide.get("latitude", 0),
        centroide_lon=centroide.get("longitude", 0),
        area_km2=float(area.get("dimensao", 0)) if area.get("dimensao") else None,
        bbox_min_lon=bbox[0].get("longitude") if len(bbox) > 0 else None,
        bbox_min_lat=bbox[0].get("latitude") if len(bbox) > 0 else None,
        bbox_max_lon=bbox[1].get("longitude") if len(bbox) > 1 else None,
        bbox_max_lat=bbox[1].get("latitude") if len(bbox) > 1 else None,
    )


async def buscar_cnae_subclasse(codigo: str) -> CnaeSubclasse:
    """Fetch CNAE subclass details with full hierarchy.

    API: GET /v2/cnae/subclasses/{codigo}

    Args:
        codigo: CNAE code (e.g. "9430800", "6201501").
    """
    data: dict[str, Any] = await http_get(f"{CNAE_URL}/subclasses/{codigo}")

    classe = data.get("classe", {})
    grupo = classe.get("grupo", {})
    divisao = grupo.get("divisao", {})
    secao = divisao.get("secao", {})

    return CnaeSubclasse(
        id=data.get("id", codigo),
        descricao=data.get("descricao", ""),
        classe_id=classe.get("id", ""),
        classe_descricao=classe.get("descricao", ""),
        grupo_id=grupo.get("id", ""),
        grupo_descricao=grupo.get("descricao", ""),
        divisao_id=divisao.get("id", ""),
        divisao_descricao=divisao.get("descricao", ""),
        secao_id=secao.get("id", ""),
        secao_descricao=secao.get("descricao", ""),
        atividades=[a.strip() for a in data.get("atividades", [])],
    )


async def listar_cnae_secoes() -> list[CnaeSecao]:
    """Fetch all 21 CNAE sections (top-level classification).

    API: GET /v2/cnae/secoes
    """
    data: list[dict[str, Any]] = await http_get(f"{CNAE_URL}/secoes")
    return [CnaeSecao(id=s["id"], descricao=s["descricao"]) for s in data]


def _normalize_text(text: str) -> str:
    """Lowercase and strip accents for friendly product matching."""
    nfkd = unicodedata.normalize("NFKD", text.strip().lower())
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch))


def resolver_produto_agro(produto: str) -> tuple[int, str]:
    """Resolve a user-supplied crop name or SIDRA code to ``(codigo, nome_oficial)``.

    Raises:
        ValueError: If no matching product is found in SIDRA PAM table 5457.
    """
    cleaned = produto.strip()
    if cleaned.isdigit():
        codigo = int(cleaned)
        if codigo in PAM_PRODUTOS:
            return codigo, PAM_PRODUTOS[codigo]
        raise ValueError(
            f"Código de produto PAM desconhecido: '{produto}'. "
            "Use listar_produtos_agro() para ver os produtos disponíveis."
        )

    norm = _normalize_text(cleaned)
    if norm in PAM_PRODUTOS_ALIASES:
        codigo = PAM_PRODUTOS_ALIASES[norm]
        return codigo, PAM_PRODUTOS[codigo]

    # Exact match against normalized official names
    for codigo, nome in PAM_PRODUTOS.items():
        if _normalize_text(nome) == norm:
            return codigo, nome

    # Substring match (prefers shorter/more specific official name)
    matches = [
        (codigo, nome) for codigo, nome in PAM_PRODUTOS.items() if norm in _normalize_text(nome)
    ]
    if matches:
        matches.sort(key=lambda item: len(item[1]))
        return matches[0]

    raise ValueError(
        f"Produto agrícola não encontrado: '{produto}'. "
        "Exemplos: soja, milho, cafe, cana-de-acucar, arroz, feijao, algodao, trigo, cacau. "
        "Use listar_produtos_agro() para consultar todos os 86 produtos da PAM/IBGE."
    )


def _parse_sidra_number(raw: Any) -> float | None:
    """Parse IBGE SIDRA numeric values, treating '-', '..', '...', 'X' as None."""
    if raw is None:
        return None
    s = str(raw).strip()
    if not s or s in {"-", "..", "...", "X", "x"}:
        return None
    try:
        return float(s.replace(",", "."))
    except ValueError:
        return None


async def consultar_agro(
    produto: str,
    ano: str = "2024",
    metrica: str = "producao",
    nivel: str = "estado",
    localidade: str = "all",
) -> list[ProducaoAgricola]:
    """Fetch agricultural production data from IBGE SIDRA/PAM (Tabela 5457).

    API: GET /v3/agregados/5457/periodos/{ano}/variaveis/{var}
         ?localidades={nivel}[{localidade}]&classificacao=782[{produto_id}]

    Args:
        produto: Crop name (e.g. "soja", "milho", "cafe") or SIDRA code.
        ano: Year or SIDRA period spec (e.g. "2024", "2022|2023", "-3").
        metrica: One of area_plantada, area_colhida, producao, rendimento, valor.
        nivel: Territorial level (pais, regiao, estado, municipio).
        localidade: IBGE code (e.g. "51" for MT) or "all".
    """
    metrica_key = _normalize_text(metrica).replace(" ", "_")
    if metrica_key not in PAM_METRICAS:
        validas = ", ".join(PAM_METRICAS.keys())
        raise ValueError(f"Métrica inválida: '{metrica}'. Métricas disponíveis: {validas}.")

    nivel_key = _normalize_text(nivel)
    if nivel_key not in NIVEIS_TERRITORIAIS:
        niveis = ", ".join(NIVEIS_TERRITORIAIS.keys())
        raise ValueError(f"Nível territorial inválido: '{nivel}'. Use: {niveis}.")

    produto_id, produto_nome = resolver_produto_agro(produto)
    metrica_info = PAM_METRICAS[metrica_key]
    variavel_id = int(metrica_info["id"])
    unidade = str(metrica_info["unidade"])
    nivel_codigo = NIVEIS_TERRITORIAIS[nivel_key]

    url = f"{AGREGADOS_URL}/{PAM_AGREGADO_ID}/periodos/{ano}/variaveis/{variavel_id}"
    params = {
        "localidades": f"{nivel_codigo}[{localidade}]",
        "classificacao": f"{PAM_CLASSIFICACAO_PRODUTO}[{produto_id}]",
    }

    data: list[dict[str, Any]] = await http_get(url, params=params)

    resultados: list[ProducaoAgricola] = []
    for variavel in data:
        for resultado in variavel.get("resultados", []):
            for serie in resultado.get("series", []):
                loc = serie.get("localidade", {})
                loc_id = str(loc.get("id", ""))
                loc_nome = str(loc.get("nome", ""))
                for periodo, valor_raw in serie.get("serie", {}).items():
                    valor_num = _parse_sidra_number(valor_raw)
                    resultados.append(
                        ProducaoAgricola(
                            localidade_id=loc_id,
                            localidade_nome=loc_nome,
                            produto=produto_nome,
                            ano=str(periodo),
                            metrica=metrica_key,
                            unidade=unidade,
                            valor=valor_num,
                            valor_bruto=str(valor_raw or ""),
                        )
                    )

    # Ordena do maior produtor para o menor (valores ausentes ao final)
    resultados.sort(
        key=lambda r: (r.valor is not None, r.valor if r.valor is not None else -1.0),
        reverse=True,
    )
    return resultados
