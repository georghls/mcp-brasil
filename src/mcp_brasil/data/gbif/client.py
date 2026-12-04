"""HTTP client for the GBIF OpenAPI v1.

Endpoints:
    - GET /v1/species/search              -> buscar_especies
    - GET /v1/species/{key}               -> obter_especie
    - GET /v1/species/match               -> resolver nome -> taxonKey
    - GET /v1/occurrence/search           -> buscar_ocorrencias
"""

from __future__ import annotations

import unicodedata
from typing import Any

from mcp_brasil._shared.http_client import http_get

from .constants import (
    DEFAULT_COUNTRY,
    DEFAULT_LIMIT,
    GBIF_BACKBONE_DATASET_KEY,
    GRUPOS_TAXONOMICOS,
    HABITATS,
    MAX_LIMIT,
    OCCURRENCE_SEARCH_URL,
    SPECIES_DETAIL_URL,
    SPECIES_MATCH_URL,
    SPECIES_SEARCH_URL,
)
from .schemas import EspecieGbif, OcorrenciaGbif, ResultadoOcorrencias


def _normalize_key(text: str) -> str:
    """Lowercase, strip accents, and replace spaces with underscores."""
    nfkd = unicodedata.normalize("NFKD", text.strip().lower())
    clean = "".join(ch for ch in nfkd if not unicodedata.combining(ch))
    return clean.replace(" ", "_").replace("-", "_")


def _extrair_nome_popular_pt(vernacular_names: list[dict[str, Any]] | None) -> str:
    """Pick a Portuguese vernacular name when available, else fallback to English/first."""
    if not vernacular_names:
        return ""
    for lang in ("por", "pt"):
        for item in vernacular_names:
            if str(item.get("language", "")).lower() == lang and item.get("vernacularName"):
                return str(item["vernacularName"]).strip()
    for item in vernacular_names:
        if str(item.get("language", "")).lower() == "eng" and item.get("vernacularName"):
            return str(item["vernacularName"]).strip()
    for item in vernacular_names:
        if item.get("vernacularName"):
            return str(item["vernacularName"]).strip()
    return ""


def _bbox_to_wkt(bbox: str) -> str:
    """Convert ``min_lon,min_lat,max_lon,max_lat`` string into a WKT POLYGON for GBIF."""
    parts = [p.strip() for p in bbox.split(",")]
    if len(parts) != 4:
        raise ValueError(
            "Parâmetro bbox inválido. Use 'min_lon,min_lat,max_lon,max_lat' (ex: '-65,-10,-55,0')."
        )
    try:
        min_lon, min_lat, max_lon, max_lat = (float(p) for p in parts)
    except ValueError as exc:
        raise ValueError("Coordenadas do bbox devem ser números decimais válidos.") from exc

    if min_lon >= max_lon or min_lat >= max_lat:
        raise ValueError("bbox inválido: min_lon deve ser < max_lon e min_lat < max_lat.")

    return (
        f"POLYGON(({min_lon} {min_lat}, {max_lon} {min_lat}, "
        f"{max_lon} {max_lat}, {min_lon} {max_lat}, {min_lon} {min_lat}))"
    )


def _resolve_grupo_key(grupo: str | None) -> int | None:
    """Resolve taxonomic group name into a GBIF Backbone taxonKey."""
    if not grupo:
        return None
    norm = _normalize_key(grupo)
    if norm in GRUPOS_TAXONOMICOS:
        return GRUPOS_TAXONOMICOS[norm][0]
    validos = ", ".join(sorted(GRUPOS_TAXONOMICOS.keys()))
    raise ValueError(f"Grupo taxonômico desconhecido: '{grupo}'. Grupos válidos: {validos}.")


def _resolve_habitat_code(habitat: str | None) -> str | None:
    """Resolve Portuguese habitat name into a GBIF habitat enum."""
    if not habitat:
        return None
    norm = _normalize_key(habitat)
    if norm in HABITATS:
        return HABITATS[norm][0]
    validos = ", ".join(sorted(HABITATS.keys()))
    raise ValueError(f"Habitat desconhecido: '{habitat}'. Habitats válidos: {validos}.")


def _parse_especie(item: dict[str, Any]) -> EspecieGbif:
    """Map raw GBIF species dict into EspecieGbif model."""
    return EspecieGbif(
        key=int(item.get("key") or 0),
        nome_cientifico=str(item.get("scientificName") or ""),
        nome_canonico=str(item.get("canonicalName") or ""),
        nome_popular=_extrair_nome_popular_pt(item.get("vernacularNames")),
        reino=str(item.get("kingdom") or ""),
        filo=str(item.get("phylum") or ""),
        classe=str(item.get("class") or ""),
        ordem=str(item.get("order") or ""),
        familia=str(item.get("family") or ""),
        rank=str(item.get("rank") or ""),
        status_taxonomico=str(item.get("taxonomicStatus") or ""),
        extinta=item.get("extinct"),
        habitats=[str(h) for h in item.get("habitats", []) if h],
    )


async def buscar_especies(
    *,
    nome: str | None = None,
    grupo: str | None = None,
    habitat: str | None = None,
    extinta: bool | None = None,
    limite: int = DEFAULT_LIMIT,
) -> list[EspecieGbif]:
    """Search animal species in the GBIF Backbone Taxonomy.

    Args:
        nome: Scientific or vernacular species name (e.g. "Panthera onca", "arara").
        grupo: Taxonomic group (e.g. "aves", "mamiferos", "repteis", "peixes").
        habitat: Habitat filter ("terrestre", "marinho", "agua_doce").
        extinta: Filter extinct (True) or extant (False) species when catalogued.
        limite: Maximum results (1..100).
    """
    cap = max(1, min(limite, MAX_LIMIT))
    higher_key = _resolve_grupo_key(grupo) or 1  # Default: Reino Animalia
    habitat_code = _resolve_habitat_code(habitat)

    params: dict[str, Any] = {
        "datasetKey": GBIF_BACKBONE_DATASET_KEY,
        "rank": "SPECIES",
        "highertaxonKey": higher_key,
        "limit": cap,
    }
    if nome:
        params["q"] = nome.strip()
    if habitat_code:
        params["habitat"] = habitat_code
    if extinta is not None:
        params["isExtinct"] = str(extinta).lower()

    data: dict[str, Any] = await http_get(SPECIES_SEARCH_URL, params=params)
    results: list[dict[str, Any]] = data.get("results", []) if isinstance(data, dict) else []
    return [_parse_especie(item) for item in results]


async def obter_especie(taxon_key: int) -> EspecieGbif:
    """Fetch detailed taxonomic profile and Portuguese vernacular names for a taxonKey."""
    item: dict[str, Any] = await http_get(f"{SPECIES_DETAIL_URL}/{taxon_key}")
    vernacular_data: dict[str, Any] = await http_get(
        f"{SPECIES_DETAIL_URL}/{taxon_key}/vernacularNames",
        params={"limit": 30},
    )
    item["vernacularNames"] = vernacular_data.get("results", [])
    return _parse_especie(item)


async def _resolver_taxon_key(especie: str) -> int | None:
    """Resolve a scientific name to its GBIF Backbone usageKey via /v1/species/match."""
    data: dict[str, Any] = await http_get(
        SPECIES_MATCH_URL,
        params={"name": especie.strip(), "kingdom": "Animalia"},
    )
    usage_key = data.get("usageKey")
    match_type = str(data.get("matchType") or "").upper()
    rank = str(data.get("rank") or "").upper()
    if usage_key is None or match_type == "NONE":
        return None
    # Passing kingdom="Animalia" makes GBIF fall back to Animalia (key=1,
    # matchType="HIGHERRANK", rank="KINGDOM") when a species name does not exist.
    if match_type == "HIGHERRANK" and rank == "KINGDOM" and int(usage_key) == 1:
        return None
    return int(usage_key)


async def buscar_ocorrencias(
    *,
    especie: str | None = None,
    taxon_key: int | None = None,
    grupo: str | None = None,
    estado: str | None = None,
    country: str = DEFAULT_COUNTRY,
    ano: str | None = None,
    bbox: str | None = None,
    limite: int = DEFAULT_LIMIT,
) -> ResultadoOcorrencias:
    """Search georeferenced fauna occurrences in Brazil (or specified country) via GBIF.

    Respects Search API limits (max 100 per call) — not intended for bulk downloads.

    Args:
        especie: Scientific name (e.g. "Panthera onca", "Cyanopsitta spixii").
        taxon_key: Explicit GBIF Backbone taxonKey (takes precedence over especie).
        grupo: Taxonomic group (e.g. "aves", "mamiferos") when no taxon_key given.
        estado: Brazilian state name for stateProvince filter (e.g. "Amazonas").
        country: ISO 3166-1 alpha-2 country code (default: "BR").
        ano: Single year ("2025") or range ("2020,2025").
        bbox: Bounding box "min_lon,min_lat,max_lon,max_lat" in WGS84.
        limite: Maximum occurrences returned (1..100).
    """
    cap = max(1, min(limite, MAX_LIMIT))
    resolved_key = taxon_key
    if resolved_key is None and especie:
        resolved_key = await _resolver_taxon_key(especie)
        if resolved_key is None:
            return ResultadoOcorrencias(total=0, ocorrencias=[])
    if resolved_key is None and grupo:
        resolved_key = _resolve_grupo_key(grupo)
    if resolved_key is None:
        resolved_key = 1  # Animalia

    params: dict[str, Any] = {
        "country": country.strip().upper(),
        "taxonKey": resolved_key,
        "hasCoordinate": "true",
        "limit": cap,
    }
    if estado:
        params["stateProvince"] = estado.strip()
    if ano:
        params["year"] = str(ano).strip()
    if bbox:
        params["geometry"] = _bbox_to_wkt(bbox)

    data: dict[str, Any] = await http_get(OCCURRENCE_SEARCH_URL, params=params)
    results: list[dict[str, Any]] = data.get("results", []) if isinstance(data, dict) else []
    total = int(data.get("count") or len(results)) if isinstance(data, dict) else 0

    ocorrencias = [
        OcorrenciaGbif(
            key=int(item.get("key") or 0),
            especie=str(item.get("species") or item.get("genericName") or ""),
            nome_cientifico=str(item.get("scientificName") or ""),
            classe=str(item.get("class") or ""),
            estado=str(item.get("stateProvince") or ""),
            pais=str(item.get("countryCode") or country.upper()),
            latitude=item.get("decimalLatitude"),
            longitude=item.get("decimalLongitude"),
            data_evento=str(item.get("eventDate") or "")[:10],
            ano=item.get("year"),
            base_registro=str(item.get("basisOfRecord") or ""),
            instituicao=str(item.get("institutionCode") or ""),
            categoria_iucn=str(item.get("iucnRedListCategory") or ""),
        )
        for item in results
    ]

    return ResultadoOcorrencias(total=total, ocorrencias=ocorrencias)
