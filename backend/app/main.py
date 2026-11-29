from fastapi import FastAPI, Depends, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.config import settings
from app.database import Base, engine, get_db
from app import models, schemas

Base.metadata.create_all(bind=engine)

app = FastAPI(title=settings.app_name, version="0.1.0", description="LAN-first restaurant Kitchen Order Ticket API")
app.add_middleware(CORSMiddleware, allow_origins=settings.allowed_origins, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

class Connections:
    def __init__(self):
        self.clients: dict[str, set[WebSocket]] = {}
    async def connect(self, restaurant_id: str, ws: WebSocket):
        await ws.accept()
        self.clients.setdefault(restaurant_id, set()).add(ws)
    def disconnect(self, restaurant_id: str, ws: WebSocket):
        self.clients.get(restaurant_id, set()).discard(ws)
    async def publish(self, restaurant_id: str, message: dict):
        dead = []
        for ws in self.clients.get(restaurant_id, set()):
            try:
                await ws.send_json(message)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(restaurant_id, ws)

hub = Connections()

@app.get("/health")
def health():
    return {"status": "ok", "service": "KOT_NEPAL", "version": "0.1.0"}

@app.post("/api/restaurants", response_model=schemas.RestaurantOut, status_code=201)
def create_restaurant(payload: schemas.RestaurantCreate, db: Session = Depends(get_db)):
    existing = db.scalar(select(models.Restaurant).where(models.Restaurant.slug == payload.slug))
    if existing:
        raise HTTPException(409, "Restaurant slug already exists")
    row = models.Restaurant(**payload.model_dump())
    db.add(row); db.commit(); db.refresh(row)
    return row

@app.get("/api/restaurants", response_model=list[schemas.RestaurantOut])
def list_restaurants(db: Session = Depends(get_db)):
    return list(db.scalars(select(models.Restaurant).order_by(models.Restaurant.name)))

@app.post("/api/restaurants/{restaurant_id}/stations", response_model=schemas.StationOut, status_code=201)
def create_station(restaurant_id: str, payload: schemas.StationCreate, db: Session = Depends(get_db)):
    restaurant = db.get(models.Restaurant, restaurant_id)
    if not restaurant:
        raise HTTPException(404, "Restaurant not found")
    row = models.Station(restaurant_id=restaurant_id, **payload.model_dump())
    db.add(row)
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(409, "Station name already exists or station could not be created")
    db.refresh(row)
    return row

@app.get("/api/restaurants/{restaurant_id}/stations", response_model=list[schemas.StationOut])
def list_stations(restaurant_id: str, db: Session = Depends(get_db)):
    return list(db.scalars(select(models.Station).where(models.Station.restaurant_id == restaurant_id, models.Station.is_active.is_(True)).order_by(models.Station.name)))

@app.post("/api/restaurants/{restaurant_id}/orders", status_code=201)
async def create_order(restaurant_id: str, payload: schemas.OrderCreate, db: Session = Depends(get_db)):
    if not db.get(models.Restaurant, restaurant_id):
        raise HTTPException(404, "Restaurant not found")
    station_ids = {item.station_id for item in payload.items}
    stations = list(db.scalars(select(models.Station).where(models.Station.restaurant_id == restaurant_id, models.Station.id.in_(station_ids), models.Station.is_active.is_(True))))
    if len(stations) != len(station_ids):
        raise HTTPException(422, "One or more stations are invalid for this restaurant")
    order = models.RestaurantOrder(restaurant_id=restaurant_id, order_number=payload.order_number, table_label=payload.table_label)
    db.add(order); db.flush()
    grouped: dict[str, list] = {}
    for item in payload.items:
        row = models.OrderItem(order_id=order.id, **item.model_dump())
        db.add(row)
        grouped.setdefault(item.station_id, []).append(row)
    db.flush()
    tickets = []
    for station_id, items in grouped.items():
        ticket = models.KOT(restaurant_id=restaurant_id, order_id=order.id, station_id=station_id, ticket_number=f"KOT-{order.order_number}-{len(tickets)+1}")
        db.add(ticket); db.flush()
        tickets.append({"id": ticket.id, "ticket_number": ticket.ticket_number, "station_id": station_id, "status": ticket.status.value, "items": [{"name": i.name, "quantity": i.quantity, "notes": i.notes} for i in items]})
    db.commit()
    await hub.publish(restaurant_id, {"type": "kot.created", "order_id": order.id, "tickets": tickets})
    return {"order_id": order.id, "order_number": order.order_number, "tickets": tickets}

@app.get("/api/restaurants/{restaurant_id}/kots")
def list_kots(restaurant_id: str, station_id: str | None = None, db: Session = Depends(get_db)):
    query = select(models.KOT).where(models.KOT.restaurant_id == restaurant_id)
    if station_id:
        query = query.where(models.KOT.station_id == station_id)
    rows = list(db.scalars(query.order_by(models.KOT.created_at.desc())))
    output = []
    for kot in rows:
        order = db.get(models.RestaurantOrder, kot.order_id)
        station = db.get(models.Station, kot.station_id)
        items = list(db.scalars(select(models.OrderItem).where(models.OrderItem.order_id == kot.order_id, models.OrderItem.station_id == kot.station_id)))
        output.append({"id": kot.id, "ticket_number": kot.ticket_number, "status": kot.status.value, "created_at": kot.created_at, "order_number": order.order_number, "table_label": order.table_label, "station": station.name, "items": [{"name": i.name, "quantity": i.quantity, "notes": i.notes} for i in items]})
    return output

@app.patch("/api/kots/{kot_id}/status")
async def update_kot_status(kot_id: str, payload: schemas.KOTStatusUpdate, db: Session = Depends(get_db)):
    kot = db.get(models.KOT, kot_id)
    if not kot:
        raise HTTPException(404, "KOT not found")
    kot.status = payload.status
    db.commit()
    await hub.publish(kot.restaurant_id, {"type": "kot.updated", "kot_id": kot.id, "status": kot.status.value})
    return {"ok": True, "kot_id": kot.id, "status": kot.status.value}

@app.websocket("/ws/{restaurant_id}")
async def websocket_updates(ws: WebSocket, restaurant_id: str):
    await hub.connect(restaurant_id, ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        hub.disconnect(restaurant_id, ws)
