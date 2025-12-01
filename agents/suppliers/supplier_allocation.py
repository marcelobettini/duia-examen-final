from typing import List, Dict, Any

from agents.suppliers.supplier_search import search_suppliers_for_item


class SupplierMatch(Dict[str, Any]):
    """
    Estructura para el resultado final de matching con proveedor.
    """


def allocate_suppliers_for_missing_items(search_results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Recibe search_results (cada entry contiene allocation)
    Devuelve una lista con matches de proveedores solo para ítems faltantes.
    """
    supplier_allocations = []

    for entry in search_results:
        allocation = entry.get("allocation")
        if not allocation:
            continue

        missing = allocation.get("missing_qty", 0)
        if missing <= 0:
            continue  # este ítem no necesita proveedor

        normalized_item = entry["item"]

        # 1) buscar proveedores compatibles
        supplier_candidates = search_suppliers_for_item(normalized_item, normalized_item["query_embedding"]) 

        if not supplier_candidates:
            supplier_allocations.append({
                "item": normalized_item,
                "missing_qty": missing,
                "supplier_match": None,
                "status": "NO_SUPPLIER_FOUND"
            })
            continue

        # 2) Ordenar por prioridad ASC (priority más chico gana)
        supplier_candidates.sort(key=lambda x: x["supplier_priority"])

        best_supplier = supplier_candidates[0]

        # 3) ya viene con el mejor repuesto interno (por score) en supplier_search
        best_part = best_supplier["best_catalog_item"]

        supplier_allocations.append({
            "item": normalized_item,
            "missing_qty": missing,
            "supplier_match": {
                "supplier_id": best_supplier["supplier_id"],
                "supplier_name": best_supplier["supplier_name"],
                "contact_email": best_supplier["contact_email"],
                "supplier_part_id": best_part["supplier_part_id"],
                "price": best_part.get("price"),
            },
            "status": "SUPPLIER_ASSIGNED"
        })

    return supplier_allocations
