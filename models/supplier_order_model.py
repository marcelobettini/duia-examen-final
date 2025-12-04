from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class SupplierOrder(BaseModel):
    supplier_order_id: Optional[str] = None
    draft_id: str
    supplier_id: str
    supplier_part_id: str
    qty: int
    price: float
    status: str = "REQUEST_PENDING"  # REQUEST_PENDING / SENT / RECEIVED / CANCELLED
    created_at: datetime
    updated_at: datetime

class PublicSupplierOrder(BaseModel):
    supplier_order_id: str
    draft_id: str
    supplier_id: str
    supplier_part_id: str
    qty: int
    price: float
    status: str
    created_at: datetime
    updated_at: datetime
