from pydantic import BaseModel
from typing import List, Optional, Any
from datetime import datetime


class InternalPlanItem(BaseModel):
    item: str
    part_id: str
    qty: int
    price: float


class SupplierPlanItem(BaseModel):
    item: str
    supplier_id: str
    supplier_name: str
    supplier_part_id: str
    price: float
    qty: int


class SummaryItem(BaseModel):
    requested_item: str
    vehicle: str
    requested_qty: int
    internal_qty: int
    supplier_qty: int


class CustomerSummary(BaseModel):
    items: List[SummaryItem]


class OrderDraftResponse(BaseModel):
    draft_id: str
    status: str
    internal_plan: List[InternalPlanItem]
    supplier_plan: List[SupplierPlanItem]
    customer_summary: CustomerSummary
    created_at: Any
    updated_at: Any
