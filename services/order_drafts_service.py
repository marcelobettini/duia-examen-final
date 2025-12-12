# services/order_drafts_service.py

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


# ============================================================
# 1) Crear borrador (draft) a partir de texto libre
# ============================================================

def create_order_draft_from_text(text: str) -> Dict[str, Any]:
    # Ejecuta el grafo → obtiene todo el análisis de la orden
    draft = run_order_flow(text)

    # Persistimos el resultado del grafo como borrador
    saved = insert_order_draft(draft)

    # Devolvemos representación pública básica del borrador
    return _public_draft_response(saved)


# ============================================================
# 2) Obtener borrador en formato público
# ============================================================

def get_public_draft(draft_id: str) -> Optional[Dict[str, Any]]:
    doc = get_order_draft_by_id(draft_id)
    if not doc:
        return None
    return _public_draft_response(doc)


# ============================================================
# 3) Aprobar borrador → crear internal y supplier orders
# ============================================================

def approve_order_draft(draft_id: str, approved_by: Optional[str] = None) -> Optional[Dict[str, Any]]:
    # 1) Recuperar el draft original
    draft = get_order_draft_by_id(draft_id)
    if not draft:
        return None

    if draft.get("status") != "PENDING_REVIEW":
        return None  # en un sistema real devolverías 409

    now = datetime.utcnow()

    # 2) Actualizar estado a APPROVED y registrar quién aprueba
    updated = update_order_draft_status(
        draft_id,
        "APPROVED",
        {"approved_at": now, "approved_by": approved_by}
    )
    if not updated:
        return None

    # ========================================================
    # 3) Crear órdenes internas (para lo que se puede servir desde stock interno)
    # ========================================================
    internal_order_ids = []

    for entry in draft.get("search_results", []):
        alloc = entry.get("allocation")
        if not alloc:
            continue

        internal_qty = alloc.get("internal_qty", 0)
        part_id = alloc.get("internal_part_id")

        if internal_qty > 0 and part_id:
            created = create_internal_order(
                draft_id=draft_id,
                part_id=part_id,
                qty=internal_qty,
            )
            internal_order_ids.append(created["internal_order_id"])

    # ========================================================
    # 4) Crear órdenes a proveedores (para lo faltante)
    # ========================================================
    supplier_order_ids = []

    for s in draft.get("supplier_allocations", []):
        if s.get("status") != "SUPPLIER_ASSIGNED":
            continue

        sm = s["supplier_match"]
        missing_qty = s.get("missing_qty", 0)

        if missing_qty <= 0:
            continue

        created = create_supplier_order(
            draft_id=draft_id,
            supplier_id=sm["supplier_id"],
            supplier_part_id=sm["supplier_part_id"],
            qty=missing_qty,
            price=sm["price"],
        )
        supplier_order_ids.append(created["supplier_order_id"])

    # ========================================================
    # 5) Resumen simple de la resolución de la orden
    # ========================================================
    summary = []
    for entry in draft.get("search_results", []):
        alloc = entry["allocation"]
        item = entry["item"]

        summary.append({
            "requested_item": item["part_name_normalized"],
            "requested_qty": alloc["requested_qty"],
            "internal_qty": alloc["internal_qty"],
            "supplier_qty": alloc["missing_qty"],
        })

    # ========================================================
    # 6) Respuesta final al cliente / frontend
    # ========================================================
    approved_at = updated.get("approved_at")
    return {
        "draft_id": str(updated["_id"]),
        "status": updated.get("status", "APPROVED"),
        "approved_by": updated.get("approved_by"),
        "approved_at": approved_at.isoformat() if isinstance(approved_at, datetime) else None,
        "summary": summary,
        "internal_orders_created": internal_order_ids,
        "supplier_orders_created": supplier_order_ids,
    }


# ============================================================
# 4) Representación pública básica del borrador
# ============================================================

def _public_draft_response(doc: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "draft_id": str(doc["_id"]),
        "status": doc.get("status"),

        # Información mínima pero útil para UI
        "items_validos": doc.get("items_validos", []),
        "items_incompletos": doc.get("items_incompletos", []),

        "created_at": doc["created_at"].isoformat() if doc.get("created_at") else None,
        "updated_at": doc["updated_at"].isoformat() if doc.get("updated_at") else None,
    }
