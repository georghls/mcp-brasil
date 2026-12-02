"""Feature GBIF — biodiversidade, taxonomia e ocorrências de fauna no Brasil."""

from mcp_brasil._shared.feature import FeatureMeta

FEATURE_META = FeatureMeta(
    name="gbif",
    description=(
        "GBIF — Global Biodiversity Information Facility: consulta de espécies "
        "(animais atuais, extintos, aves, terrestres e aquáticos) e ocorrências "
        "georreferenciadas de fauna no Brasil."
    ),
    version="0.1.0",
    api_base="https://api.gbif.org/v1",
    requires_auth=False,
    tags=["fauna", "animais", "biodiversidade", "especies", "aves", "meio-ambiente", "gbif"],
)
