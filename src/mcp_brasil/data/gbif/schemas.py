"""Pydantic models for GBIF API responses."""

from __future__ import annotations

from pydantic import BaseModel, Field


class EspecieGbif(BaseModel):
    """Espécie taxonômica catalogada na GBIF Backbone Taxonomy."""

    key: int
    nome_cientifico: str
    nome_canonico: str = ""
    nome_popular: str = ""
    reino: str = ""
    filo: str = ""
    classe: str = ""
    ordem: str = ""
    familia: str = ""
    rank: str = ""
    status_taxonomico: str = ""
    extinta: bool | None = None
    habitats: list[str] = Field(default_factory=list)


class OcorrenciaGbif(BaseModel):
    """Registro georreferenciado de ocorrência de fauna no GBIF."""

    key: int
    especie: str = ""
    nome_cientifico: str = ""
    classe: str = ""
    estado: str = ""
    pais: str = "BR"
    latitude: float | None = None
    longitude: float | None = None
    data_evento: str = ""
    ano: int | None = None
    base_registro: str = ""
    instituicao: str = ""
    categoria_iucn: str = ""


class ResultadoOcorrencias(BaseModel):
    """Envelope paginado de ocorrências retornadas pelo GBIF."""

    total: int = 0
    ocorrencias: list[OcorrenciaGbif] = Field(default_factory=list)
