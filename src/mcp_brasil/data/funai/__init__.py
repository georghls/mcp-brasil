"""Feature FUNAI — terras indígenas, portarias demarcatórias e aldeias (GeoServer WFS)."""

from mcp_brasil._shared.feature import FeatureMeta

FEATURE_META = FeatureMeta(
    name="funai",
    description=(
        "FUNAI — Fundação Nacional dos Povos Indígenas: consulta de terras indígenas "
        "(poligonais, fases de regularização e portarias) e aldeias via GeoServer WFS oficial."
    ),
    version="0.1.0",
    api_base="https://geoserver.funai.gov.br/geoserver/Funai/wfs",
    requires_auth=False,
    tags=["terras-indigenas", "aldeias", "funai", "indigenas", "meio-ambiente", "geo"],
)
