"""Resources for the FUNAI feature — static reference metadata for LLM context."""

from __future__ import annotations

import json

from .constants import CAMADAS_CATALOGO, FASES_TI


def fases_regularizacao() -> str:
    """Etapas oficiais do processo de demarcação de Terras Indígenas na FUNAI."""
    return json.dumps({"fases": list(FASES_TI)}, ensure_ascii=False)


def camadas_geoserver() -> str:
    """Catálogo das principais camadas WFS públicas do GeoServer da FUNAI."""
    return json.dumps(list(CAMADAS_CATALOGO), ensure_ascii=False)
