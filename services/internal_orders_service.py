# services/internal_orders_service.py

from datetime import datetime
from typing import Optional, Dict, Any

from bson import ObjectId
from config.mongodb import client
from config.settings import DB_NAME

db = client[DB_NAME]
col_internal_orders = db["internal_orders"]


def create_internal_order(draft_id: str, part_id: str, qty: int) -> Dict[str, Any]:
    """
    Crea una orden interna a partir de un borrador aprobado.
    Devuelve un dict JSON-serializable con internal_order_id como string.
    """
    now = datetime.utcnow()
    oid = ObjectId()

    doc = {
        "_id": oid,
        "draft_id": draft_id,
        "part_id": part_id,
        "qty": qty,
        "status": "RESERVED",      # estado inicial del inventario interno
        "created_at": now,
        "updated_at": now,
    }

    col_internal_orders.insert_one(doc)

    return {
        "internal_order_id": str(oid),
        "draft_id": draft_id,
        "part_id": part_id,
        "qty": qty,
        "status": doc["status"],
        "created_at": now.isoformat(),
        "updated_at": now.isoformat(),
    }


def get_internal_order(order_id: str) -> Optional[Dict[str, Any]]:
    """
    Recupera una internal_order por id y devuelve un JSON limpio.
    """
    try:
        oid = ObjectId(order_id)
    except Exception:
        return None

    doc = col_internal_orders.find_one({"_id": oid})
    if not doc:
        return None

    return {
        "internal_order_id": str(doc["_id"]),
        "draft_id": doc.get("draft_id"),
        "part_id": doc.get("part_id"),
        "qty": doc.get("qty"),
        "status": doc.get("status"),
        "created_at": doc["created_at"].isoformat() if doc.get("created_at") else None,
        "updated_at": doc["updated_at"].isoformat() if doc.get("updated_at") else None,
    }
