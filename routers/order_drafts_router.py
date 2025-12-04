from bson import ObjectId
from fastapi import APIRouter, HTTPException
from config.mongodb import client
from pydantic import BaseModel
from typing import Optional

from agents.internal.helpers.pricing import get_price
from config.settings import DB_NAME
from models.order_draft_model import OrderDraftResponse
from services.order_drafts_service import (
    create_order_draft_from_text,
    approve_order_draft,
)

router = APIRouter(prefix="/orders", tags=["orders"])
db = client[DB_NAME]
col_order_drafts = db["order_drafts"]
col_internal_orders = db["internal_orders"]
col_supplier_orders = db["supplier_orders"]

class CreateDraftRequest(BaseModel):
    text: str


class ApproveDraftRequest(BaseModel):
    approved_by: Optional[str] = None


@router.post("/draft")
def create_draft(body: CreateDraftRequest):
    draft = create_order_draft_from_text(body.text)
    return draft


@router.get("/draft/{draft_id}", response_model=OrderDraftResponse)
def get_order_draft(draft_id: str):
    doc = col_order_drafts.find_one({"_id": ObjectId(draft_id)}) # type: ignore
    if not doc:
        raise HTTPException(404, "Draft not found")

    # ---- Construcción del JSON consolidado ----

    internal_plan = []
    for alloc in doc.get("allocations", []):
        if alloc["decision"] == "FULL":
            internal_plan.append({
                "item": doc["normalized_items"][0]["part_name_normalized"],
                "part_id": alloc["internal_part_id"],
                "qty": alloc["internal_qty"],
                "price": get_price(alloc["internal_part_id"]),  
            })

    supplier_plan = []
    for s in doc.get("supplier_allocations", []):
        if s["status"] == "SUPPLIER_ASSIGNED":
            supplier_plan.append({
                "item": s["item"]["part_name_normalized"],
                "supplier_id": s["supplier_match"]["supplier_id"],
                "supplier_name": s["supplier_match"]["supplier_name"],
                "supplier_part_id": s["supplier_match"]["supplier_part_id"],
                "price": s["supplier_match"]["price"],
                "qty": s["missing_qty"],
            })

    # resumen simple para frontend
    summary_items = []
    for entry in doc["search_results"]:
        alloc = entry["allocation"]
        i = entry["item"]
        summary_items.append({
            "requested_item": i["part_name_normalized"],
            "vehicle": f"{i['vehicle_make']} {i['vehicle_model']}",
            "requested_qty": alloc["requested_qty"],
            "internal_qty": alloc["internal_qty"],
            "supplier_qty": alloc["missing_qty"],
        })

    return {
        "draft_id": str(doc["_id"]),
        "status": doc["status"],
        "internal_plan": internal_plan,
        "supplier_plan": supplier_plan,
        "customer_summary": { "items": summary_items },
        "created_at": doc["created_at"],
        "updated_at": doc["updated_at"],
    }

@router.get("/internal/{internal_order_id}")
def get_internal_order(internal_order_id: str):
    doc = col_internal_orders.find_one({"_id": ObjectId(internal_order_id)})
    if not doc:
        raise HTTPException(404)
    doc["internal_order_id"] = str(doc["_id"])
    return doc


@router.get("/supplier/{supplier_order_id}")
def get_supplier_order(supplier_order_id: str):
    doc = col_supplier_orders.find_one({"_id": ObjectId(supplier_order_id)})
    if not doc:
        raise HTTPException(404)
    doc["supplier_order_id"] = str(doc["_id"])
    return doc


@router.post("/draft/{draft_id}/approve")
def approve_draft(draft_id: str, body: ApproveDraftRequest):
    result = approve_order_draft(draft_id, body.approved_by)
    if not result:
        # En un sistema real diferenciarías 404 vs 409 (status inválido)
        raise HTTPException(status_code=400, detail="Draft cannot be approved")
    return result
