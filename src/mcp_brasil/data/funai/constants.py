"""Constants for the FUNAI GeoServer WFS feature."""

from __future__ import annotations

FUNAI_WFS_URL = "https://geoserver.funai.gov.br/geoserver/Funai/wfs"

# Camadas WFS oficiais publicadas pela FUNAI
LAYER_TIS_POLIGONAIS = "Funai:tis_poligonais"
LAYER_TIS_PORTARIAS = "Funai:tis_poligonais_portarias"
LAYER_ALDEIAS = "Funai:aldeias_pontos"
LAYER_TIS_EM_ESTUDO = "Funai:tis_pontos"

# Projeções de atributos (excluem `the_geom` MultiPolygon para respostas enxutas ao LLM)
TIS_PROPERTY_NAMES = (
    "terrai_codigo,terrai_nome,etnia_nome,municipio_nome,uf_sigla,"
    "superficie_perimetro_ha,fase_ti,modalidade_ti,cr,faixa_fronteira,data_atualizacao"
)
TIS_PORTARIAS_PROPERTY_NAMES = (
    "terrai_codigo,terrai_nome,etnia_nome,municipio_nome,uf_sigla,"
    "superficie_perimetro_ha,fase_ti,modalidade_ti,cr,faixa_fronteira,"
    "data_em_estudo,tit_em_estudo,data_delimitada,tit_delimitada,"
    "data_declarada,tit_declarada,data_homologada,tit_homologada,"
    "data_regularizada,tit_regularizada"
)
ALDEIAS_PROPERTY_NAMES = (
    "cod_aldeia,nome_aldeia,cod_ti,cod_municipio,nommunic,nomuf,"
    "nome_cr,flag_ativo,coord_lat,coord_long"
)

FASES_TI: tuple[str, ...] = (
    "Regularizada",
    "Homologada",
    "Declarada",
    "Delimitada",
    "Em Estudo",
    "Encaminhada RI",
)

# Camada Funai:aldeias_pontos usa nome por extenso em `nomuf` (ex: "Amazonas")
UF_PARA_NOME_ESTADO: dict[str, str] = {
    "AC": "Acre",
    "AL": "Alagoas",
    "AP": "Amapá",
    "AM": "Amazonas",
    "BA": "Bahia",
    "CE": "Ceará",
    "DF": "Distrito Federal",
    "ES": "Espírito Santo",
    "GO": "Goiás",
    "MA": "Maranhão",
    "MT": "Mato Grosso",
    "MS": "Mato Grosso do Sul",
    "MG": "Minas Gerais",
    "PA": "Pará",
    "PB": "Paraíba",
    "PR": "Paraná",
    "PE": "Pernambuco",
    "PI": "Piauí",
    "RJ": "Rio de Janeiro",
    "RN": "Rio Grande do Norte",
    "RS": "Rio Grande do Sul",
    "RO": "Rondônia",
    "RR": "Roraima",
    "SC": "Santa Catarina",
    "SP": "São Paulo",
    "SE": "Sergipe",
    "TO": "Tocantins",
}

CAMADAS_CATALOGO: tuple[dict[str, str], ...] = (
    {
        "layer": LAYER_TIS_POLIGONAIS,
        "titulo": "Terras Indígenas (poligonais)",
        "geometria": "MultiPolygon",
    },
    {
        "layer": LAYER_TIS_PORTARIAS,
        "titulo": "Terras Indígenas com Portarias e Datas de Publicação",
        "geometria": "MultiPolygon",
    },
    {
        "layer": LAYER_ALDEIAS,
        "titulo": "Aldeias Indígenas (pontos)",
        "geometria": "Point",
    },
    {
        "layer": LAYER_TIS_EM_ESTUDO,
        "titulo": "Terras Indígenas em Estudo (pontos)",
        "geometria": "Point",
    },
)

DEFAULT_LIMIT = 30
MAX_LIMIT = 100
WFS_TIMEOUT_SECONDS = 45.0
