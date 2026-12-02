"""Resources for the GBIF feature — static reference catalogs for LLM context."""

from __future__ import annotations

import json

from .constants import GRUPOS_TAXONOMICOS, HABITATS


def grupos_taxonomicos() -> str:
    """Lista dos grupos taxonômicos suportados pela feature GBIF."""
    data = [
        {"grupo": k, "taxon_key": v[0], "descricao": v[1]}
        for k, v in sorted(GRUPOS_TAXONOMICOS.items())
    ]
    return json.dumps(data, ensure_ascii=False)


def habitats_gbif() -> str:
    """Lista dos filtros de habitat suportados pela feature GBIF."""
    data = [
        {"habitat": k, "codigo_gbif": v[0], "descricao": v[1]}
        for k, v in sorted(HABITATS.items())
    ]
    return json.dumps(data, ensure_ascii=False)
