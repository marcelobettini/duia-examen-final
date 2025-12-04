from typing import Dict, Any, Optional
from bson import ObjectId
from datetime import datetime

from config.mongodb import client
from config.settings import DB_NAME, ORDER_DRAFTS_COLLECTION_NAME

db = client[DB_NAME]
col_order_drafts = db[ORDER_DRAFTS_COLLECTION_NAME]


def insert_order_draft(draft: Dict[str, Any]) -> Dict[str, Any]:
    now = datetime.utcnow()
    draft["created_at"] = now
    draft["updated_at"] = now
    draft["status"] = draft.get("status", "PENDING_REVIEW")

    result = col_order_drafts.insert_one(draft)
    draft["_id"] = result.inserted_id
    return draft


def get_order_draft_by_id(draft_id: str) -> Optional[Dict[str, Any]]:
    try:
        oid = ObjectId(draft_id)
    except Exception:
        return None
    return col_order_drafts.find_one({"_id": oid})


def update_order_draft_status(
    draft_id: str,
    new_status: str,
    extra_fields: Optional[Dict[str, Any]] = None
) -> Optional[Dict[str, Any]]:
    try:
        oid = ObjectId(draft_id)
    except Exception:
        return None

    update_doc: Dict[str, Any] = {
        "status": new_status,
        "updated_at": datetime.utcnow()
    }
    if extra_fields:
        update_doc.update(extra_fields)

    result = col_order_drafts.find_one_and_update(
        {"_id": oid},
        {"$set": update_doc},
        return_document=True  # type: ignore
    )

    return result
