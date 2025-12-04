from typing import Dict, Any, Optional
from datetime import datetime

from agents.order_graph import run_order_flow
from repositories.order_drafts_repository import (
    insert_order_draft,
    get_order_draft_by_id,
    update_order_draft_status,
)
from services.internal_orders_service import create_internal_order
from services.supplier_orders_service import create_supplier_order


def create_order_draft_from_text(text: str) -> Dict[str, Any]:
    # 1) invocar grafo → order_draft
    draft = run_order_flow(text)  # esto ya devuelve el JSON compacto de draft

    # 2) persistir en Mongo
    saved = insert_order_draft(draft)

    # 3) formatear respuesta externa
    return _public_draft_response(saved)


def get_public_draft(draft_id: str) -> Optional[Dict[str, Any]]:
    doc = get_order_draft_by_id(draft_id)
    if not doc:
        return None
    return _public_draft_response(doc)


def approve_order_draft(draft_id: str, approved_by: Optional[str] = None) -> Optional[Dict[str, Any]]:
    draft = get_order_draft_by_id(draft_id)
    if not draft:
        return None

    if draft.get("status") != "PENDING_REVIEW":
        return None  # o lanzar 409

    now = datetime.utcnow()

    # 1) Cambiar estado del draft
    extra = {
        "approved_at": now,
        "approved_by": approved_by,
    }
    updated = update_order_draft_status(draft_id, "APPROVED", extra)
    if not updated:
        return None

    # 2) GENERAR INTERNAL ORDERS
    internal_order_ids = []
    for entry in draft.get("search_results", []):
        alloc = entry.get("allocation")
        if not alloc:
            continue
        if alloc["internal_qty"] > 0:
            doc = create_internal_order(
                draft_id=draft_id,
                part_id=alloc["internal_part_id"],
                qty=alloc["internal_qty"]
            )
            internal_order_ids.append(str(doc["_id"]))

    # 3) GENERAR SUPPLIER ORDERS
    supplier_order_ids = []
    for s in draft.get("supplier_allocations", []):
        if s.get("status") == "SUPPLIER_ASSIGNED":
            sm = s["supplier_match"]
            doc = create_supplier_order(
                draft_id=draft_id,
                supplier_id=sm["supplier_id"],
                supplier_part_id=sm["supplier_part_id"],
                qty=s["missing_qty"],
                price=sm["price"]
            )
            supplier_order_ids.append(str(doc["_id"]))

    # 4) Construir resumen (conserva tu formato)
    items = draft.get("items", []) or []
    supplier_items = [
        it for it in items
        if (it.get("resolution") or {}).get("type") in ("SUPPLIER", "MIX")
    ]
    internal_items = [
        it for it in items
        if (it.get("resolution") or {}).get("type") in ("INTERNAL", "MIX")
    ]

    return {
        "draft_id": draft_id,
        "status": "APPROVED",
        "approved_by": approved_by,
        "approved_at": now.isoformat(),

        # tus datos actuales
        "order_summary": {
            "total_items": len(items),
            "internal_items_count": len(internal_items),
            "supplier_items_count": len(supplier_items),
        },

        # NUEVO: referencias reales de ERP
        "internal_orders_created": internal_order_ids,
        "supplier_orders_created": supplier_order_ids,
    }



def _public_draft_response(doc: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "draft_id": str(doc["_id"]),
        "status": doc.get("status"),
        "source": doc.get("source", {}),
        "items": doc.get("requested_items", []),
        "created_at": doc.get("created_at").isoformat() if doc.get("created_at") else None, # type: ignore
        "updated_at": doc.get("updated_at").isoformat() if doc.get("updated_at") else None, # type: ignore
    }
