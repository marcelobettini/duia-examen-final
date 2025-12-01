from typing import List, Dict, Any
from langchain_huggingface.embeddings import HuggingFaceEmbeddings
from agents.suppliers.supplier_search import search_suppliers_for_item
from config.settings import EMBEDDING_MODEL

embedder = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)


def supplier_allocation_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Nodo que asigna proveedores para ítems con stock faltante.
    """

    search_results = state.get("search_results", []) or []
    supplier_allocations: List[Dict[str, Any]] = []

    for entry in search_results:
        alloc = entry.get("allocation")
        if not alloc:
            continue

        missing_qty = alloc.get("missing_qty", 0)
        if missing_qty <= 0:
            continue

        normalized_item = entry["item"]

        # 1) EMBEDDING
        semantic_query = normalized_item["semantic_query"]
        query_emb = embedder.embed_query(semantic_query)

        # 2) BUSCAR PROVEEDORES
        supplier_candidates = search_suppliers_for_item(normalized_item, query_emb)

        if not supplier_candidates:
            supplier_allocations.append({
                "item": normalized_item,
                "missing_qty": missing_qty,
                "supplier_match": None,
                "status": "NO_SUPPLIER_FOUND"
            })
            continue

        # Mejor proveedor
        best_candidate = supplier_candidates[0]
        best_item = best_candidate["best_catalog_item"]

        # 3) ASIGNACIÓN
        supplier_allocations.append({
            "item": normalized_item,
            "missing_qty": missing_qty,
            "supplier_match": {
                "supplier_id": best_candidate["supplier_id"],
                "supplier_name": best_candidate["supplier_name"],
                "contact_email": best_candidate.get("contact_email"),
                "supplier_part_id": best_item["supplier_part_id"],
                "price": best_item["price"]
            },
            "status": "SUPPLIER_ASSIGNED"
        })

    state["supplier_allocations"] = supplier_allocations
    return state


