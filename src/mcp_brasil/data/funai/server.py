"""FUNAI feature server — registers tools, resources, and prompts.

This file only registers components. Zero business logic (ADR-001 rule #4).
"""

from fastmcp import FastMCP

from .prompts import panorama_terras_indigenas
from .resources import camadas_geoserver, fases_regularizacao
from .tools import buscar_aldeias, buscar_terras_indigenas, detalhar_terra_indigena

mcp = FastMCP("mcp-brasil-funai")

# Tools
mcp.tool(
    buscar_terras_indigenas,
    tags={"busca", "terras-indigenas", "funai", "geo", "ambiental"},
)
mcp.tool(
    detalhar_terra_indigena,
    tags={"consulta", "terras-indigenas", "portarias", "funai"},
)
mcp.tool(buscar_aldeias, tags={"busca", "aldeias", "funai", "geo"})

# Resources (URIs without namespace prefix — mount adds "funai/" automatically)
mcp.resource("data://fases-regularizacao", mime_type="application/json")(fases_regularizacao)
mcp.resource("data://camadas-geoserver", mime_type="application/json")(camadas_geoserver)

# Prompts
mcp.prompt(panorama_terras_indigenas)
