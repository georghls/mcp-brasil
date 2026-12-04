"""HTTP client for the FUNAI GeoServer (OGC WFS 2.0.0).

Camadas consultadas:
    - Funai:tis_poligonais              -> buscar_terras_indigenas
    - Funai:tis_poligonais_portarias    -> detalhar_terra_indigena
    - Funai:aldeias_pontos              -> buscar_aldeias

Nota sobre TLS (ICP-Brasil):
    O servidor ``geoserver.funai.gov.br`` utiliza cadeia ICP-Brasil que em alguns
    ambientes Linux não consta no bundle CA padrão. É possível informar um bundle
    CA personalizado via ``MCP_BRASIL_FUNAI_CA_BUNDLE`` ou configurar
    ``MCP_BRASIL_FUNAI_VERIFY_SSL=false`` quando necessário.
"""

from __future__ import annotations

import os
from typing import Any

from mcp_brasil._shared.http_client import http_get

from .constants import (
    ALDEIAS_PROPERTY_NAMES,
    DEFAULT_LIMIT,
    FUNAI_WFS_URL,
    LAYER_ALDEIAS,
    LAYER_TIS_POLIGONAIS,
    LAYER_TIS_PORTARIAS,
    MAX_LIMIT,
    TIS_PORTARIAS_PROPERTY_NAMES,
    TIS_PROPERTY_NAMES,
    UF_PARA_NOME_ESTADO,
    WFS_TIMEOUT_SECONDS,
)
from .schemas import (
    AldeiaIndigena,
    ResultadoAldeias,
    ResultadoTerrasIndigenas,
    TerraIndigena,
    TerraIndigenaDetalhe,
)


def _get_tls_verify() -> bool | str:
    """Resolve TLS verification setting for FUNAI GeoServer."""
    ca_bundle = os.environ.get("MCP_BRASIL_FUNAI_CA_BUNDLE", "").strip()
    if ca_bundle:
        return ca_bundle
    flag = os.environ.get("MCP_BRASIL_FUNAI_VERIFY_SSL", "true").strip().lower()
    return flag not in {"0", "false", "no"}


def _escape_cql(value: str) -> str:
    """Escape single quotes in CQL_FILTER literals."""
    return value.strip().replace("'", "''")


def _clean_date(value: Any) -> str:
    """Normalize GeoServer ISO date values like '2023-09-05Z' to '2023-09-05'."""
    if not value:
        return ""
    return str(value).strip().rstrip("Z")[:10]


def _parse_bbox_cql(bbox: str) -> str:
    """Validate ``min_lon,min_lat,max_lon,max_lat`` and return GeoServer CQL BBOX clause."""
    parts = [p.strip() for p in bbox.split(",")]
    if len(parts) != 4:
        raise ValueError(
            "Parâmetro bbox inválido. Use 'min_lon,min_lat,max_lon,max_lat' (ex: '-65,-5,-55,2')."
        )
    try:
        min_lon, min_lat, max_lon, max_lat = (float(p) for p in parts)
    except ValueError as exc:
        raise ValueError("Coordenadas do bbox devem ser números decimais válidos.") from exc

    if min_lon >= max_lon or min_lat >= max_lat:
        raise ValueError("bbox inválido: min_lon deve ser < max_lon e min_lat < max_lat.")

    return f"BBOX(the_geom,{min_lon},{min_lat},{max_lon},{max_lat},'EPSG:4326')"


async def _wfs_get_feature(
    type_name: str,
    *,
    property_names: str,
    cql_clauses: list[str],
    limite: int,
) -> dict[str, Any]:
    """Execute a lightweight WFS 2.0.0 GetFeature JSON query (no heavy polygons)."""
    cap = max(1, min(limite, MAX_LIMIT))
    params: dict[str, Any] = {
        "service": "WFS",
        "version": "2.0.0",
        "request": "GetFeature",
        "typeNames": type_name,
        "outputFormat": "application/json",
        "propertyName": property_names,
        "count": str(cap),
    }
    if cql_clauses:
        params["CQL_FILTER"] = " AND ".join(cql_clauses)

    data: dict[str, Any] = await http_get(
        FUNAI_WFS_URL,
        params=params,
        timeout=WFS_TIMEOUT_SECONDS,
        verify=_get_tls_verify(),
    )
    return data if isinstance(data, dict) else {}


def _parse_ti(props: dict[str, Any]) -> TerraIndigena:
    """Convert raw GeoServer properties dict into TerraIndigena model."""
    area_raw = props.get("superficie_perimetro_ha")
    return TerraIndigena(
        codigo=int(props.get("terrai_codigo") or 0),
        nome=str(props.get("terrai_nome") or ""),
        etnia=str(props.get("etnia_nome") or ""),
        municipios=str(props.get("municipio_nome") or ""),
        uf=str(props.get("uf_sigla") or ""),
        area_ha=float(area_raw) if area_raw is not None else None,
        fase=str(props.get("fase_ti") or ""),
        modalidade=str(props.get("modalidade_ti") or ""),
        coordenacao_regional=str(props.get("cr") or ""),
        faixa_fronteira=str(props.get("faixa_fronteira") or ""),
        data_atualizacao=str(props.get("data_atualizacao") or ""),
    )


async def buscar_terras_indigenas(
    *,
    nome: str | None = None,
    uf: str | None = None,
    situacao: str | None = None,
    etnia: str | None = None,
    bbox: str | None = None,
    limite: int = DEFAULT_LIMIT,
) -> ResultadoTerrasIndigenas:
    """Search Indigenous Lands (Terras Indígenas) in FUNAI GeoServer WFS.

    Args:
        nome: Partial or full TI name (case-insensitive).
        uf: 2-letter state code (e.g. "AM", "PA", "RR"). Matches multi-state TIs.
        situacao: Regularization phase (e.g. "Regularizada", "Homologada", "Declarada").
        etnia: Indigenous people / ethnicity name filter (case-insensitive).
        bbox: Bounding box "min_lon,min_lat,max_lon,max_lat" in EPSG:4326.
        limite: Max records to return (1..100).
    """
    clauses: list[str] = []
    if nome:
        clauses.append(f"terrai_nome ILIKE '%{_escape_cql(nome)}%'")
    if uf:
        uf_clean = uf.strip().upper()
        clauses.append(f"uf_sigla LIKE '%{_escape_cql(uf_clean)}%'")
    if situacao:
        clauses.append(f"fase_ti ILIKE '%{_escape_cql(situacao)}%'")
    if etnia:
        clauses.append(f"etnia_nome ILIKE '%{_escape_cql(etnia)}%'")
    if bbox:
        clauses.append(_parse_bbox_cql(bbox))

    data = await _wfs_get_feature(
        LAYER_TIS_POLIGONAIS,
        property_names=TIS_PROPERTY_NAMES,
        cql_clauses=clauses,
        limite=limite,
    )
    features: list[dict[str, Any]] = data.get("features", [])
    total = int(data.get("totalFeatures") or len(features))
    terras = [_parse_ti(f.get("properties") or {}) for f in features]
    return ResultadoTerrasIndigenas(total=total, terras=terras)


async def detalhar_terra_indigena(identificador: str) -> TerraIndigenaDetalhe | None:
    """Fetch full demarcation timeline & legal decrees for a Terra Indígena.

    Args:
        identificador: Numeric FUNAI TI code (e.g. "101") or partial TI name (e.g. "Yanomami").
    """
    cleaned = identificador.strip()
    if not cleaned:
        raise ValueError("Informe o código FUNAI ou o nome da Terra Indígena.")

    if cleaned.isdigit():
        clauses = [f"terrai_codigo={int(cleaned)}"]
    else:
        clauses = [f"terrai_nome ILIKE '%{_escape_cql(cleaned)}%'"]

    data = await _wfs_get_feature(
        LAYER_TIS_PORTARIAS,
        property_names=TIS_PORTARIAS_PROPERTY_NAMES,
        cql_clauses=clauses,
        limite=1,
    )
    features: list[dict[str, Any]] = data.get("features", [])
    if not features:
        return None

    props = features[0].get("properties") or {}
    base = _parse_ti(props)
    return TerraIndigenaDetalhe(
        **base.model_dump(),
        data_em_estudo=_clean_date(props.get("data_em_estudo")),
        titulo_em_estudo=str(props.get("tit_em_estudo") or ""),
        data_delimitada=_clean_date(props.get("data_delimitada")),
        titulo_delimitada=str(props.get("tit_delimitada") or ""),
        data_declarada=_clean_date(props.get("data_declarada")),
        titulo_declarada=str(props.get("tit_declarada") or ""),
        data_homologada=_clean_date(props.get("data_homologada")),
        titulo_homologada=str(props.get("tit_homologada") or ""),
        data_regularizada=_clean_date(props.get("data_regularizada")),
        titulo_regularizada=str(props.get("tit_regularizada") or ""),
    )


async def buscar_aldeias(
    *,
    nome: str | None = None,
    uf: str | None = None,
    municipio: str | None = None,
    codigo_ti: int | None = None,
    bbox: str | None = None,
    limite: int = DEFAULT_LIMIT,
) -> ResultadoAldeias:
    """Search Indigenous Villages (Aldeias Indígenas) in FUNAI GeoServer WFS.

    Args:
        nome: Partial village name (case-insensitive).
        uf: 2-letter state code (e.g. "AM", "MS") or full state name.
        municipio: Municipality name filter (case-insensitive).
        codigo_ti: FUNAI numeric Terra Indígena code.
        bbox: Bounding box "min_lon,min_lat,max_lon,max_lat" in EPSG:4326.
        limite: Max records to return (1..100).
    """
    clauses: list[str] = []
    if nome:
        clauses.append(f"nome_aldeia ILIKE '%{_escape_cql(nome)}%'")
    if uf:
        uf_norm = uf.strip().upper()
        estado_nome = UF_PARA_NOME_ESTADO.get(uf_norm, uf.strip())
        clauses.append(f"nomuf ILIKE '%{_escape_cql(estado_nome)}%'")
    if municipio:
        clauses.append(f"nommunic ILIKE '%{_escape_cql(municipio)}%'")
    if codigo_ti is not None:
        clauses.append(f"cod_ti={int(codigo_ti)}")
    if bbox:
        clauses.append(_parse_bbox_cql(bbox))

    data = await _wfs_get_feature(
        LAYER_ALDEIAS,
        property_names=ALDEIAS_PROPERTY_NAMES,
        cql_clauses=clauses,
        limite=limite,
    )
    features: list[dict[str, Any]] = data.get("features", [])
    total = int(data.get("totalFeatures") or len(features))

    aldeias: list[AldeiaIndigena] = []
    for feat in features:
        props = feat.get("properties") or {}
        cod_ti_raw = props.get("cod_ti")
        lat_raw = props.get("coord_lat")
        lon_raw = props.get("coord_long")
        aldeias.append(
            AldeiaIndigena(
                codigo=int(props.get("cod_aldeia") or 0),
                nome=str(props.get("nome_aldeia") or ""),
                codigo_ti=int(cod_ti_raw) if cod_ti_raw is not None else None,
                municipio=str(props.get("nommunic") or ""),
                estado=str(props.get("nomuf") or ""),
                coordenacao_regional=str(props.get("nome_cr") or ""),
                ativa=str(props.get("flag_ativo") or "A").upper() == "A",
                latitude=float(lat_raw) if lat_raw is not None else None,
                longitude=float(lon_raw) if lon_raw is not None else None,
            )
        )

    return ResultadoAldeias(total=total, aldeias=aldeias)
