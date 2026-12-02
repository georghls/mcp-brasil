"""Constants for the GBIF feature."""

from __future__ import annotations

GBIF_API_BASE = "https://api.gbif.org/v1"
SPECIES_SEARCH_URL = f"{GBIF_API_BASE}/species/search"
SPECIES_MATCH_URL = f"{GBIF_API_BASE}/species/match"
SPECIES_DETAIL_URL = f"{GBIF_API_BASE}/species"
OCCURRENCE_SEARCH_URL = f"{GBIF_API_BASE}/occurrence/search"

# GBIF Backbone Taxonomy UUID (evita duplicatas de checklists secundários)
GBIF_BACKBONE_DATASET_KEY = "d7dddbf4-2cf0-4f39-9b2a-bb099caae36c"

DEFAULT_COUNTRY = "BR"
DEFAULT_LIMIT = 20
MAX_LIMIT = 100

# Mapeamento de grupos taxonômicos amigáveis (sem acento) -> taxonKey na GBIF Backbone
GRUPOS_TAXONOMICOS: dict[str, tuple[int, str]] = {
    "animais": (1, "Animalia (todos os animais)"),
    "fauna": (1, "Animalia (todos os animais)"),
    "aves": (212, "Aves"),
    "passaros": (212, "Aves"),
    "mamiferos": (359, "Mammalia (mamíferos)"),
    "repteis": (358, "Reptilia (répteis)"),
    "anfibios": (131, "Amphibia (anfíbios)"),
    "peixes": (204, "Actinopterygii (peixes ósseos)"),
    "insetos": (216, "Insecta (insetos)"),
    "aracnideos": (367, "Arachnida (aracnídeos)"),
    "moluscos": (52, "Mollusca (moluscos)"),
    "crustaceos": (229, "Malacostraca (crustáceos)"),
}

# Habitats suportados pelo endpoint /v1/species/search da API GBIF
HABITATS: dict[str, tuple[str, str]] = {
    "terrestre": ("TERRESTRIAL", "Terrestre"),
    "marinho": ("MARINE", "Marinho"),
    "agua_doce": ("FRESHWATER", "Água doce"),
    "aquatico": ("FRESHWATER", "Água doce / aquático"),
}
