from typing import TypedDict, List, Dict, Any, Optional, Literal

#
# 1) Tipos de apoyo
#

class NormalizedItem(TypedDict, total=False):
    qty: int
    part_name_raw: str
    part_name_normalized: str
    brand_repuesto: Optional[str]
    vehicle_make: str
    vehicle_model: str
    year: Optional[int]
    position: Optional[str]
    side: Optional[str]
    semantic_query: str
    flags: Dict[str, Any]


class PartCandidate(TypedDict, total=False):
    _id: Any
    part_name: str
    category: str
    brand: str
    vehicle_make: str
    vehicle_model: str
    year_range: Optional[str]
    price: float
    stock: int
    score: float          # score de similitud del embedding
    final_score: float    # score rerankeado (si ya lo calculas)


class ItemAllocation(TypedDict, total=False):
    decision: Literal["FULL", "PARTIAL", "NONE"]
    requested_qty: int
    internal_qty: int
    missing_qty: int
    internal_part_id: Optional[str]


class SearchResultEntry(TypedDict, total=False):
    item: NormalizedItem
    candidates: List[PartCandidate]
    allocation: ItemAllocation


class DecisionState(TypedDict, total=False):
    # ya existen en tu estado actual:
    items_validos: List[Dict[str, Any]]
    items_incompletos: List[Dict[str, Any]]
    normalized_items: List[NormalizedItem]
    search_results: List[SearchResultEntry]

    # nuevo campo agregado por este nodo:
    allocations: List[ItemAllocation]


#
# 2) Lógica de decisión para un item
#

def _decide_for_item(entry: SearchResultEntry) -> ItemAllocation:
    item = entry["item"] # type: ignore
    requested = int(item.get("qty") or 0)

    candidates = entry.get("candidates", []) or []

    # Caso base: no hay candidatos internos
    if not candidates:
        return {
            "decision": "NONE",
            "requested_qty": requested,
            "internal_qty": 0,
            "missing_qty": requested,
            "internal_part_id": None,
        }

    # Tomamos el mejor candidato (lista ya rerankeada)
    best = candidates[0]
    stock = int(best.get("stock") or 0)
    part_id_raw = best.get("_id")

    internal_part_id = str(part_id_raw) if part_id_raw is not None else None

    # Sin stock disponible
    if stock <= 0:
        return {
            "decision": "NONE",
            "requested_qty": requested,
            "internal_qty": 0,
            "missing_qty": requested,
            "internal_part_id": internal_part_id,
        }

    # Stock suficiente
    if stock >= requested:
        return {
            "decision": "FULL",
            "requested_qty": requested,
            "internal_qty": requested,
            "missing_qty": 0,
            "internal_part_id": internal_part_id,
        }

    # Stock parcial
    missing = requested - stock
    return {
        "decision": "PARTIAL",
        "requested_qty": requested,
        "internal_qty": stock,
        "missing_qty": missing,
        "internal_part_id": internal_part_id,
    }


#
# 3) Nodo para LangGraph
#

def internal_decision_node(state: DecisionState) -> DecisionState:
    """
    Nodo de decisión sobre stock interno.

    Entra:
      - state["search_results"]: lista de { item, candidates }

    Sale:
      - state["search_results"]: cada entry con campo "allocation"
      - state["allocations"]: lista plana de allocations (para uso posterior)
    """
    search_results = state.get("search_results", []) or []
    allocations: List[ItemAllocation] = []

    for entry in search_results:
        alloc = _decide_for_item(entry)
        entry["allocation"] = alloc
        allocations.append(alloc)

    state["search_results"] = search_results
    state["allocations"] = allocations

    return state
