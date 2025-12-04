from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from bson import ObjectId

class InternalOrder(BaseModel):
    internal_order_id: Optional[str] = None  # str(ObjectId)
    draft_id: str
    part_id: str
    qty: int
    status: str = "RESERVED"  # RESERVED / EXECUTED / CANCELLED
    created_at: datetime
    updated_at: datetime

class PublicInternalOrder(BaseModel):
    internal_order_id: str
    draft_id: str
    part_id: str
    qty: int
    status: str
    created_at: datetime
    updated_at: datetime
