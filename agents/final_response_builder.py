import uuid
from typing import Dict, Any, List

def build_final_response(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Convierte el estado del grafo en un JSON final limpio y apto para producción.
    """

    order_id = f"ORD-{uuid.uuid4()}"  # puedes cambiarlo por tu propio generador

    requested_items = []
    for it in state.get("normalized_items", []):
        requested_items.append({
            "part_name": it["part_name_normalized"],
            "qty": it["qty"],
            "vehicle_make": it["vehicle_make"],
            "vehicle_model": it["vehicle_model"],
            "year": it["year"],
        })

    # -------------------------------------------------------
    # INTERNAL INVENTORY
    # -------------------------------------------------------
    fulfilled = []
    pending = []

    allocations = state.get("allocations", []) or []
    search_results = state.get("search_results", []) or []

    for alloc, entry in zip(allocations, search_results):
        item = entry["item"]

        if alloc["internal_qty"] > 0:
            fulfilled.append({
                "part_name": item["part_name_normalized"],
                "qty": alloc["internal_qty"],
                "internal_part_id": alloc.get("internal_part_id"),
            })

        if alloc["missing_qty"] > 0:
            pending.append({
                "part_name": item["part_name_normalized"],
                "qty_missing": alloc["missing_qty"],
            })

    # -------------------------------------------------------
    # SUPPLIER ORDERS
    # -------------------------------------------------------
    suppliers_raw = state.get("supplier_allocations", []) or []

    supplier_orders_map = {}

    for s in suppliers_raw:
        match = s.get("supplier_match")
        if not match:
            continue

        sup_id = match["supplier_id"]

        if sup_id not in supplier_orders_map:
            supplier_orders_map[sup_id] = {
                "supplier_id": match["supplier_id"],
                "supplier_name": match["supplier_name"],
                "contact_email": match["contact_email"],
                "items": []
            }

        supplier_orders_map[sup_id]["items"].append({
            "part_name": s["item"]["part_name_normalized"],
            "supplier_part_id": match["supplier_part_id"],
            "vehicle_make": s["item"]["vehicle_make"],
            "vehicle_model": s["item"]["vehicle_model"],
            "year": s["item"]["year"],
            "qty": s["missing_qty"],
            "unit_price": match["price"]
        })

    supplier_orders = list(supplier_orders_map.values())

    # -------------------------------------------------------
    # GLOBAL STATUS
    # -------------------------------------------------------
    if all(a["decision"] == "FULL" for a in allocations):
        status = "INTERNAL_ONLY"
    elif all(a["decision"] == "NONE" for a in allocations):
        status = "EXTERNAL_ONLY"
    elif any(a["decision"] == "PARTIAL" for a in allocations):
        status = "PARTIAL"
    else:
        status = "MIX"

    # -------------------------------------------------------
    # RESPUESTA FINAL
    # -------------------------------------------------------
    return {
        "order_id": order_id,
        "status": status,
        "order": {
            "requested_items": requested_items
        },
        "internal_inventory": {
            "fulfilled": fulfilled,
            "pending": pending
        },
        "supplier_orders": supplier_orders
    }
