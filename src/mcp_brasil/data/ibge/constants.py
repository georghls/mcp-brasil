"""Constants for the IBGE feature."""

# API base URLs
IBGE_API_BASE = "https://servicodados.ibge.gov.br/api"
LOCALIDADES_URL = f"{IBGE_API_BASE}/v1/localidades"
NOMES_URL = f"{IBGE_API_BASE}/v2/censos/nomes"
AGREGADOS_URL = f"{IBGE_API_BASE}/v3/agregados"
CNAE_URL = f"{IBGE_API_BASE}/v2/cnae"
MALHAS_URL = f"{IBGE_API_BASE}/v3/malhas"

# Níveis territoriais para a API de agregados
# Formato: N{nivel}[{localidade}] ou N{nivel}[all]
NIVEIS_TERRITORIAIS = {
    "pais": "N1",
    "regiao": "N2",
    "estado": "N3",
    "mesorregiao": "N7",
    "microrregiao": "N9",
    "municipio": "N6",
}

# Agregados populares para consultas diretas
AGREGADOS_POPULARES: dict[str, dict[str, int | str]] = {
    "populacao": {
        "id": 6579,
        "variavel": 9324,
        "descricao": "População residente estimada",
    },
    "pib": {
        "id": 5938,
        "variavel": 37,
        "descricao": "Produto Interno Bruto a preços correntes",
    },
    "pib_per_capita": {
        "id": 6784,
        "variavel": 9812,
        "descricao": "PIB per capita — valores correntes (apenas nível país)",
    },
    "area_territorial": {
        "id": 1301,
        "variavel": 615,
        "descricao": "Área territorial (km²)",
    },
}

# --- Produção Agrícola Municipal (PAM / SIDRA Tabela 5457) ---
# Tabela 5457 unifica lavouras temporárias (1612) e permanentes (1613), 1974-2025.
PAM_AGREGADO_ID = 5457
PAM_CLASSIFICACAO_PRODUTO = 782
PAM_ANO_PADRAO = "2024"
PAM_DEFAULT_LIMIT = 30
PAM_MAX_LIMIT = 100

PAM_METRICAS: dict[str, dict[str, int | str]] = {
    "area_plantada": {
        "id": 8331,
        "nome": "Área plantada ou destinada à colheita",
        "unidade": "hectares",
    },
    "area_colhida": {
        "id": 216,
        "nome": "Área colhida",
        "unidade": "hectares",
    },
    "producao": {
        "id": 214,
        "nome": "Quantidade produzida",
        "unidade": "toneladas",
    },
    "rendimento": {
        "id": 112,
        "nome": "Rendimento médio da produção",
        "unidade": "kg/ha",
    },
    "valor": {
        "id": 215,
        "nome": "Valor da produção",
        "unidade": "mil reais",
    },
}

# Catálogo oficial de produtos da tabela SIDRA 5457 (classificação 782)
PAM_PRODUTOS: dict[int, str] = {
    0: "Total",
    40129: "Abacate",
    40092: "Abacaxi",
    83388: "Abóbora",
    45982: "Açaí",
    83399: "Acerola",
    40329: "Alfafa fenada",
    83389: "Alface",
    40130: "Algodão arbóreo (em caroço)",
    40099: "Algodão herbáceo (em caroço)",
    40100: "Alho",
    40101: "Amendoim (em casca)",
    40102: "Arroz (em casca)",
    40103: "Aveia (em grão)",
    40131: "Azeitona",
    40136: "Banana (cacho)",
    40104: "Batata-doce",
    40105: "Batata-inglesa",
    40137: "Borracha (látex coagulado)",
    40468: "Borracha (látex líquido)",
    40138: "Cacau (em amêndoa)",
    40139: "Café (em grão) Total",
    40140: "Café (em grão) Arábica",
    40141: "Café (em grão) Canephora",
    40330: "Caju",
    40106: "Cana-de-açúcar",
    40331: "Cana para forragem",
    83390: "Canola",
    40142: "Caqui",
    40143: "Castanha de caju",
    40107: "Cebola",
    83391: "Cenoura",
    40108: "Centeio (em grão)",
    40109: "Cevada (em grão)",
    40144: "Chá-da-índia (folha verde)",
    83392: "Chuchu",
    40145: "Coco-da-baía",
    83400: "Cupuaçu",
    40146: "Dendê (cacho de coco)",
    40147: "Erva-mate (folha verde)",
    40110: "Ervilha (em grão)",
    40111: "Fava (em grão)",
    40112: "Feijão (em grão)",
    40148: "Figo",
    40113: "Fumo (em folha)",
    83395: "Gergelim",
    40114: "Girassol (em grão)",
    40149: "Goiaba",
    83401: "Graviola",
    40150: "Guaraná (semente)",
    83393: "Inhame",
    40115: "Juta (fibra)",
    40151: "Laranja",
    40152: "Limão",
    40116: "Linho (semente)",
    40260: "Maçã",
    40117: "Malva (fibra)",
    40261: "Mamão",
    40118: "Mamona (baga)",
    40119: "Mandioca",
    40262: "Manga",
    40263: "Maracujá",
    40264: "Marmelo",
    40120: "Melancia",
    40121: "Melão",
    40122: "Milho (em grão)",
    83394: "Milho verde",
    83396: "Morango",
    40265: "Noz (fruto seco)",
    40266: "Palmito",
    40267: "Pera",
    40268: "Pêssego",
    40269: "Pimenta-do-reino",
    83397: "Pimentão",
    40123: "Rami (fibra)",
    83398: "Repolho",
    40270: "Sisal ou agave (fibra)",
    40124: "Soja (em grão)",
    40125: "Sorgo (em grão)",
    40271: "Tangerina",
    40126: "Tomate",
    40127: "Trigo (em grão)",
    40128: "Triticale (em grão)",
    40272: "Tungue (fruto seco)",
    40273: "Urucum (semente)",
    40274: "Uva",
}

# Atalhos amigáveis (sem acento, minúsculos) -> código SIDRA na classificação 782
PAM_PRODUTOS_ALIASES: dict[str, int] = {
    "total": 0,
    "soja": 40124,
    "milho": 40122,
    "cafe": 40139,
    "cafe arabica": 40140,
    "cafe conilon": 40141,
    "cafe robusta": 40141,
    "cana": 40106,
    "cana de acucar": 40106,
    "cana-de-acucar": 40106,
    "arroz": 40102,
    "feijao": 40112,
    "algodao": 40099,
    "trigo": 40127,
    "mandioca": 40119,
    "laranja": 40151,
    "cacau": 40138,
    "acai": 45982,
    "banana": 40136,
    "batata": 40105,
    "tomate": 40126,
    "uva": 40274,
    "sorgo": 40125,
    "amendoim": 40101,
    "fumo": 40113,
    "tabaco": 40113,
    "coco": 40145,
    "dende": 40146,
    "erva-mate": 40147,
    "erva mate": 40147,
    "maca": 40260,
    "mamao": 40261,
    "manga": 40262,
    "maracuja": 40263,
    "melancia": 40120,
    "melao": 40121,
}
