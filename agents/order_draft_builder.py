from typing import Dict, Any, List, TypedDict, Optional

class OrderDraft(TypedDict, total=False):
    status: str
    source: Dict[str, Any]
    items: List[Dict[str, Any]]


def _infer_resolution_type(
    internal_decision: Optional[Dict[str, Any]],
    supplier_alloc: Optional[Dict[str, Any]]
) -> str:
    """
    Devuelve uno de: "INTERNAL", "SUPPLIER", "MIX", "NONE".
    """
    if not internal_decision:
        # Sin info interna, si hay supplier → SUPPLIER, si no → NONE
        return "SUPPLIER" if supplier_alloc and supplier_alloc.get("supplier_match") else "NONE"

    decision = internal_decision.get("decision")

    if decision == "FULL":
        return "INTERNAL"
    if decision == "NONE":
        if supplier_alloc and supplier_alloc.get("supplier_match"):
            return "SUPPLIER"
        return "NONE"
    if decision == "PARTIAL":
        if supplier_alloc and supplier_alloc.get("supplier_match"):
            return "MIX"
        # Si es parcial pero no se asignó supplier, lo tratamos como NONE (o podrías usar "INTERNAL" parcial)
        return "NONE"

    # Fallback conservador
    return "NONE"


def build_order_draft_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Construye un draft de orden compacto a partir del estado actual del grafo.
    No persiste en DB (eso lo hará la capa de servicio), solo arma el JSON final.
    """

    raw_text: str = state.get("raw_text", "")
    items_validos: List[Dict[str, Any]] = state.get("items_validos", []) or []
    normalized_items: List[Dict[str, Any]] = state.get("normalized_items", []) or []
    search_results: List[Dict[str, Any]] = state.get("search_results", []) or []
    allocations: List[Dict[str, Any]] = state.get("allocations", []) or []
    supplier_allocations: List[Dict[str, Any]] = state.get("supplier_allocations", []) or []

    # Mapear supplier_allocations por semantic_query (puedes elegir otra clave)
    supplier_map: Dict[str, Dict[str, Any]] = {}
    for sa in supplier_allocations:
        item = sa.get("item") or {}
        key = item.get("semantic_query")
        if key:
            supplier_map[key] = sa

    draft_items: List[Dict[str, Any]] = []

    # Recorremos por índice, asumiendo que items_validos, normalized_items, search_results
    # están alineados (como los vienes construyendo)
    for idx, norm_item in enumerate(normalized_items):
        original = items_validos[idx] if idx < len(items_validos) else {}
        search_entry = search_results[idx] if idx < len(search_results) else {}
        internal_decision = search_entry.get("allocation")

        semantic_key = norm_item.get("semantic_query")
        supplier_alloc = supplier_map.get(semantic_key) # type: ignore

        # Data interna
        internal_part_id = None
        internal_qty = 0
        if internal_decision:
            internal_part_id = internal_decision.get("internal_part_id")
            internal_qty = internal_decision.get("internal_qty", 0)

        # Data proveedor
        supplier_block: Optional[Dict[str, Any]] = None
        if supplier_alloc and supplier_alloc.get("supplier_match"):
            sm = supplier_alloc["supplier_match"]
            supplier_block = {
                "supplier_id": sm["supplier_id"],
                "supplier_name": sm["supplier_name"],
                "contact_email": sm.get("contact_email"),
                "supplier_part_id": sm["supplier_part_id"],
                "part_name": sm.get("part_name"),
                "brand": sm.get("brand"),
                "category": sm.get("category"),
                "vehicle_make": sm.get("vehicle_make"),
                "vehicle_model": sm.get("vehicle_model"),
                "year_range": sm.get("year_range"),
                "unit_price": sm.get("price"),
                "qty": supplier_alloc.get("missing_qty", 0)
            }

        resolution_type = _infer_resolution_type(internal_decision, supplier_alloc)

        # Item del draft
        draft_item = {
            "item_id": idx + 1,
            "requested_qty": int(norm_item.get("qty") or 0),
            "original": {
                "cantidad": original.get("cantidad"),
                "repuesto": original.get("repuesto"),
                "marca_repuesto": original.get("marca_repuesto"),
                "vehiculo_marca": original.get("vehiculo_marca"),
                "vehiculo_modelo": original.get("vehiculo_modelo"),
                "vehiculo_anio": original.get("vehiculo_anio"),
            },
            "normalized": {
                "part_name": norm_item.get("part_name_normalized"),
                "brand_repuesto": norm_item.get("brand_repuesto"),
                "vehicle_make": norm_item.get("vehicle_make"),
                "vehicle_model": norm_item.get("vehicle_model"),
                "year": norm_item.get("year"),
                "position": norm_item.get("position"),
                "side": norm_item.get("side"),
            },
            "resolution": {
                "type": resolution_type,
                "internal": {
                    "part_id": internal_part_id,
                    "qty": internal_qty,
                },
                "supplier": supplier_block,
            },
        }

        draft_items.append(draft_item)

    order_draft: OrderDraft = {
        "status": "PENDING_REVIEW",
        "source": {
            "raw_text": raw_text
        },
        "items": draft_items,
    }

    state["order_draft"] = order_draft
    return state
