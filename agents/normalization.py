import re
from typing import TypedDict, Optional, List, Dict, Any

# ---------------------------------------------------------
# 1) Palabras clave para limpiar
# ---------------------------------------------------------

GENERIC_BRAND_WORDS = {
    "compatible", "compatibles",
    "universal", "universales",
    "generico", "genérico", "generica", "genérica",
    "original", "originales",
    "genuino", "genuina", "genuinos", "genuinas",
}

POSITION_WORDS_FRONT = {
    "delantero", "delantera", "delanteros", "delanteras", "adelante"
}
POSITION_WORDS_REAR = {
    "trasero", "trasera", "traseros", "traseras", "atrás", "detrás", "atras", "detras"
}

SIDE_WORDS_RIGHT = {"derecho", "derechos", "derecha", "derechas", "der"}
SIDE_WORDS_LEFT = {"izquierdo", "izquierda", "izquierdos", "izquierdas", "izq"}


# ---------------------------------------------------------
# 2) Definición del estado del nodo para LangGraph
# ---------------------------------------------------------

class ParsedItem(TypedDict, total=False):
    cantidad: int
    repuesto: str
    marca_repuesto: Optional[str]
    vehiculo_marca: str
    vehiculo_modelo: str
    vehiculo_anio: Optional[Any]  # puede ser int, dict, None


class NormalizedItem(TypedDict, total=False):
    qty: int
    part_name_raw: str
    part_name_normalized: str
    brand_repuesto: Optional[str]
    vehicle_make: str
    vehicle_model: str
    year: Optional[Any]
    position: Optional[str]
    side: Optional[str]
    semantic_query: str
    flags: Dict[str, Any]


class NormalizationState(TypedDict, total=False):
    items_validos: List[ParsedItem]
    items_incompletos: List[Dict[str, Any]]
    normalized_items: List[NormalizedItem]


# ---------------------------------------------------------
# 3) Normalización de un ítem
# ---------------------------------------------------------

def normalize_single_item(item: ParsedItem) -> NormalizedItem:
    qty = item.get("cantidad")
    part_name_raw = item.get("repuesto", "") or ""
    brand_repuesto_raw = (item.get("marca_repuesto") or "").strip()
    vehicle_make_raw = (item.get("vehiculo_marca") or "").strip()
    vehicle_model_raw = (item.get("vehiculo_modelo") or "").strip()
    year_raw = item.get("vehiculo_anio")

    # Normalizamos a lower
    part_name_lower = part_name_raw.lower()
    vehicle_make = vehicle_make_raw.lower()
    vehicle_model = vehicle_model_raw.lower()

    # --- 1) Detectar posición y lado (sin borrar las palabras del nombre) ---
    tokens = re.split(r"\s+", part_name_lower)

    position = None
    side = None

    # posición
    if any(t in POSITION_WORDS_FRONT for t in tokens):
        position = "delantera"

    if any(t in POSITION_WORDS_REAR for t in tokens):
        position = "trasera"

    # lado
    if any(t in SIDE_WORDS_RIGHT for t in tokens):
        side = "derecha"

    if any(t in SIDE_WORDS_LEFT for t in tokens):
        side = "izquierda"

    # part_name_clean: limpiamos espacios extra pero NO singularizamos
    part_name_clean = " ".join(tokens).strip()

    # --- 2) Normalizar la marca del repuesto ---
    flags = {
        "generic_compatible": False,
        "needs_disambiguation": False,
        "non_automotive": False,
    }

    brand_repuesto = brand_repuesto_raw.lower() if brand_repuesto_raw else None

    # Si la "marca" es en realidad algo genérico (compatible, universal, etc.)
    if brand_repuesto and brand_repuesto in GENERIC_BRAND_WORDS:
        brand_repuesto = None
        flags["generic_compatible"] = True

    # También quitamos estas palabras genéricas del nombre
    tokens2 = re.split(r"\s+", part_name_clean)
    tokens2 = [t for t in tokens2 if t not in GENERIC_BRAND_WORDS]
    part_name_clean = " ".join(tokens2).strip()

    if not part_name_clean:
        part_name_clean = part_name_lower.strip()

    # --- 3) Año ---
    year = year_raw  # lo usamos tal cual (puede ser None o int)

    # --- 4) semantic_query (para embeddings / vector search) ---
    # Usamos el nombre limpio, pero respetando la estructura de cómo generaste embeddings:
    # "part_name compatible con vehicle_make vehicle_model"
    semantic_query = f"{part_name_clean} compatible con {vehicle_make} {vehicle_model}".strip()

    return {
        "qty": qty,
        "part_name_raw": part_name_raw,
        "part_name_normalized": part_name_clean,
        "brand_repuesto": brand_repuesto,
        "vehicle_make": vehicle_make,
        "vehicle_model": vehicle_model,
        "year": year,
        "position": position,
        "side": side,
        "semantic_query": semantic_query,
        "flags": flags,
    }


# ---------------------------------------------------------
# 4) Normalizar todos los ítems válidos
# ---------------------------------------------------------

def normalize_items(state: NormalizationState) -> NormalizationState:
    """
    NODE de normalización para LangGraph.
    Toma items_validos y genera normalized_items.
    """
    items = state.get("items_validos", [])
    normalized = [normalize_single_item(it) for it in items]

    state["normalized_items"] = normalized
    return state
