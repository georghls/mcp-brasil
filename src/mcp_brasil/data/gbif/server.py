"""GBIF feature server — registers tools, resources, and prompts.

This file only registers components. Zero business logic (ADR-001 rule #4).
"""

from fastmcp import FastMCP

from .prompts import levantamento_fauna
from .resources import grupos_taxonomicos, habitats_gbif
from .tools import buscar_especies, buscar_ocorrencias, obter_especie

mcp = FastMCP("mcp-brasil-gbif")

# Tools
mcp.tool(buscar_especies, tags={"busca", "fauna", "animais", "especies", "biodiversidade"})
mcp.tool(obter_especie, tags={"consulta", "fauna", "especie", "taxonomia"})
mcp.tool(buscar_ocorrencias, tags={"busca", "fauna", "ocorrencias", "geo", "biodiversidade"})

# Resources (URIs without namespace prefix — mount adds "gbif/" automatically)
mcp.resource("data://grupos-taxonomicos", mime_type="application/json")(grupos_taxonomicos)
mcp.resource("data://habitats", mime_type="application/json")(habitats_gbif)

# Prompts
mcp.prompt(levantamento_fauna)
