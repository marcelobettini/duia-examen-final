from datetime import datetime
from bson import ObjectId
from config.mongodb import client
from config.settings import DB_NAME

db = client[DB_NAME]
col_supplier_orders = db["supplier_orders"]

def create_supplier_order(draft_id: str, supplier_id: str, supplier_part_id: str, qty: int, price: float):
    now = datetime.utcnow()
    doc = {
        "_id": ObjectId(),
        "draft_id": draft_id,
        "supplier_id": supplier_id,
        "supplier_part_id": supplier_part_id,
        "qty": qty,
        "price": price,
        "status": "REQUEST_PENDING",
        "created_at": now,
        "updated_at": now,
    }
    col_supplier_orders.insert_one(doc)
    doc["supplier_order_id"] = str(doc["_id"])
    return doc
