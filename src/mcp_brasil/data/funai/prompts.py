"""Prompts for the FUNAI feature."""

from __future__ import annotations


def panorama_terras_indigenas(uf_ou_regiao: str) -> str:
    """Gera um roteiro de análise socioambiental de Terras Indígenas para uma UF ou região.

    Args:
        uf_ou_regiao: Sigla de UF (ex: "AM", "RR", "MT") ou nome da região.
    """
    return (
        f"Elabore um panorama de Terras Indígenas para '{uf_ou_regiao}' usando as tools FUNAI "
        "e, quando pertinente, cruzando com dados ambientais do INPE:\n"
        "1. Liste as Terras Indígenas com `funai_buscar_terras_indigenas` agrupando por fase "
        "de regularização (Regularizada, Homologada, Declarada, Delimitada, Em Estudo).\n"
        "2. Detalhe as maiores TIs via `funai_detalhar_terra_indigena` destacando etnias, "
        "área em hectares e atos demarcatórios.\n"
        "3. Opcionalmente, verifique pressão ambiental no mesmo estado via `inpe_alertas_deter` "
        "e `inpe_buscar_focos_queimadas`."
    )
