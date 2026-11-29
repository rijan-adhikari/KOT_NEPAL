from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict
from app.models import TicketStatus

class RestaurantCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    slug: str = Field(min_length=2, max_length=100, pattern=r"^[a-z0-9-]+$")

class RestaurantOut(BaseModel):
    id: str
    name: str
    slug: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class StationCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    code: str = Field(min_length=2, max_length=40, pattern=r"^[a-z0-9_-]+$")

class StationOut(BaseModel):
    id: str
    restaurant_id: str
    name: str
    code: str
    is_active: bool
    model_config = ConfigDict(from_attributes=True)

class OrderItemCreate(BaseModel):
    name: str = Field(min_length=1, max_length=180)
    quantity: int = Field(ge=1, le=500)
    station_id: str
    notes: str | None = Field(default=None, max_length=1000)

class OrderCreate(BaseModel):
    order_number: str = Field(min_length=1, max_length=50)
    table_label: str | None = Field(default=None, max_length=80)
    items: list[OrderItemCreate] = Field(min_length=1, max_length=100)

class KOTStatusUpdate(BaseModel):
    status: TicketStatus
