from typing import Any, Dict, List, Optional
from pydantic import BaseModel

# ---------------------------
# Models
# ---------------------------
class Contact(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None

class OrderItem(BaseModel):
    name: Optional[str] = None
    qty: Optional[int] = None
    size_or_weight: Optional[str] = None

class Order(BaseModel):
    items: List[OrderItem] = []
    delivery_date: Optional[str] = None
    payment_method: Optional[str] = None
    contact: Optional[Contact] = Contact()

# ---------------------------
# Chat models
# ---------------------------
class ChatRequest(BaseModel):
    user_message: str

class ChatResponse(BaseModel):
    session_id: str
    assistant_message: str
    state: Dict[str, Any]

# ---------------------------
# Default state template
# ---------------------------
DEFAULT_STATE: Dict[str, Any] = {
    "status": "extraction",
    "order": Order().model_dump(),
    "transcript": [],
    "user_message": "",
    "assistant_message": "",
    "missing_fields": [],
}
