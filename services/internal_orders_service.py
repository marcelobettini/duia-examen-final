from datetime import datetime
from bson import ObjectId
from config.mongodb import client
from config.settings import DB_NAME

db = client[DB_NAME]
col_internal_orders = db["internal_orders"]

def create_internal_order(draft_id: str, part_id: str, qty: int):
    now = datetime.utcnow()
    doc = {
        "_id": ObjectId(),
        "draft_id": draft_id,
        "part_id": part_id,
        "qty": qty,
        "status": "RESERVED",
        "created_at": now,
        "updated_at": now,
    }
    col_internal_orders.insert_one(doc)
    doc["internal_order_id"] = str(doc["_id"])
    return doc
