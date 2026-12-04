"""Pydantic models for FUNAI GeoServer WFS responses."""

from __future__ import annotations

from pydantic import BaseModel, Field


class TerraIndigena(BaseModel):
    """Terra Indígena catalogada na camada Funai:tis_poligonais."""

    codigo: int
    nome: str
    etnia: str = ""
    municipios: str = ""
    uf: str = ""
    area_ha: float | None = Field(default=None, description="Área do perímetro em hectares")
    fase: str = ""
    modalidade: str = ""
    coordenacao_regional: str = ""
    faixa_fronteira: str = ""
    data_atualizacao: str = ""


class TerraIndigenaDetalhe(TerraIndigena):
    """Detalhes e histórico de portarias demarcatórias (Funai:tis_poligonais_portarias)."""

    data_em_estudo: str = ""
    titulo_em_estudo: str = ""
    data_delimitada: str = ""
    titulo_delimitada: str = ""
    data_declarada: str = ""
    titulo_declarada: str = ""
    data_homologada: str = ""
    titulo_homologada: str = ""
    data_regularizada: str = ""
    titulo_regularizada: str = ""


class AldeiaIndigena(BaseModel):
    """Aldeia indígena catalogada na camada Funai:aldeias_pontos."""

    codigo: int
    nome: str
    codigo_ti: int | None = None
    municipio: str = ""
    estado: str = ""
    coordenacao_regional: str = ""
    ativa: bool = True
    latitude: float | None = None
    longitude: float | None = None


class ResultadoTerrasIndigenas(BaseModel):
    """Envelope de resultados de Terras Indígenas do GeoServer FUNAI."""

    total: int = 0
    terras: list[TerraIndigena] = Field(default_factory=list)


class ResultadoAldeias(BaseModel):
    """Envelope de resultados de Aldeias Indígenas do GeoServer FUNAI."""

    total: int = 0
    aldeias: list[AldeiaIndigena] = Field(default_factory=list)
