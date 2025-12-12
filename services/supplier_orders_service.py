# services/supplier_orders_service.py

from datetime import datetime
from typing import Optional, Dict, Any

from bson import ObjectId
from config.mongodb import client
from config.settings import DB_NAME

db = client[DB_NAME]
col_supplier_orders = db["supplier_orders"]


def create_supplier_order(
    draft_id: str,
    supplier_id: str,
    supplier_part_id: str,
    qty: int,
    price: float,
) -> Dict[str, Any]:
    """
    Crea una orden a proveedor a partir de un borrador aprobado.
    Devuelve un dict JSON-serializable con supplier_order_id como string.
    """
    now = datetime.utcnow()
    oid = ObjectId()

    doc = {
        "_id": oid,
        "draft_id": draft_id,
        "supplier_id": supplier_id,
        "supplier_part_id": supplier_part_id,
        "qty": qty,
        "price": price,
        "status": "REQUEST_PENDING",   # estado inicial para órdenes al proveedor
        "created_at": now,
        "updated_at": now,
    }

    col_supplier_orders.insert_one(doc)

    return {
        "supplier_order_id": str(oid),
        "draft_id": draft_id,
        "supplier_id": supplier_id,
        "supplier_part_id": supplier_part_id,
        "qty": qty,
        "price": price,
        "status": doc["status"],
        "created_at": now.isoformat(),
        "updated_at": now.isoformat(),
    }


def get_supplier_order(order_id: str) -> Optional[Dict[str, Any]]:
    """
    Recupera una supplier_order por id y devuelve un JSON limpio.
    """
    try:
        oid = ObjectId(order_id)
    except Exception:
        return None

    doc = col_supplier_orders.find_one({"_id": oid})
    if not doc:
        return None

    return {
        "supplier_order_id": str(doc["_id"]),
        "draft_id": doc.get("draft_id"),
        "supplier_id": doc.get("supplier_id"),
        "supplier_part_id": doc.get("supplier_part_id"),
        "qty": doc.get("qty"),
        "price": doc.get("price"),
        "status": doc.get("status"),
        "created_at": doc["created_at"].isoformat() if doc.get("created_at") else None,
        "updated_at": doc["updated_at"].isoformat() if doc.get("updated_at") else None,
    }


