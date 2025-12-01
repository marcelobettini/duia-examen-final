from typing import Dict, Any
from agents.suppliers.supplier_search import search_suppliers_for_item

def supplier_search_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """Busca alternativas en proveedores según los ítems con faltantes."""
    search_results = state.get("search_results", []) or []
    supplier_results = []

    for entry in search_results:
        alloc = entry.get("allocation")
        if not alloc:
            continue

        # Solo buscamos si falta stock interno
        if alloc["decision"] in ("NONE", "PARTIAL") and alloc["missing_qty"] > 0:
            item = entry["item"]
            supplier_candidates = search_suppliers_for_item(item) # type: ignore

            supplier_results.append({
                "item": item,
                "missing_qty": alloc["missing_qty"],
                "supplier_candidates": supplier_candidates
            })

    state["supplier_results"] = supplier_results
    return state
