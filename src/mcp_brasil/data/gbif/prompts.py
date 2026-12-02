"""Prompts for the GBIF feature."""

from __future__ import annotations


def levantamento_fauna(regiao_ou_especie: str) -> str:
    """Gera um roteiro estruturado de levantamento de fauna brasileira via GBIF.

    Args:
        regiao_ou_especie: Nome de estado/bioma ou espécie alvo (ex: "Pantanal", "Panthera onca").
    """
    return (
        f"Realize um levantamento de biodiversidade focado em '{regiao_ou_especie}' utilizando "
        "as tools da feature GBIF:\n"
        "1. Busque as espécies relevantes com `gbif_buscar_especies` identificando taxonKey, "
        "status taxonômico e habitat (terrestre, marinho ou água doce).\n"
        "2. Consulte ocorrências georreferenciadas no Brasil via `gbif_buscar_ocorrencias` "
        "para verificar distribuição espacial, período recente e categoria IUCN.\n"
        "3. Consolide os achados destacando espécies ameaçadas (IUCN CR/EN/VU/NT) e "
        "incluindo atribuição oficial ao GBIF."
    )
