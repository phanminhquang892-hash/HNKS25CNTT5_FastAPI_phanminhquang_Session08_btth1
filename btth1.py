from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
app = FastAPI(title="API Quản lý tiến độ giao hàng Logistics")
carriers = [
    {"id": 1, "code": "GHN", "name": "Giao Hang Nhanh", "max_weight_capacity": 5000, "status": "ACTIVE"},
    {"id": 2, "code": "GHTK", "name": "Giao Hang Tiet Kiem", "max_weight_capacity": 3000, "status": "ACTIVE"},
    {"id": 3, "code": "VTP", "name": "Viettel Post", "max_weight_capacity": 10000, "status": "SUSPENDED"}
]

shipments = [
    {
        "id": 1,
        "carrier_id": 1,
        "order_reference": "ORD-2026-001",
        "total_weight": 4200,
        "dispatch_date": "2026-07-01",
        "shift": "MORNING"
    }
]

VALID_STATUS = ["ACTIVE", "INACTIVE", "SUSPENDED"]
VALID_SHIFT = ["MORNING", "AFTERNOON", "NIGHT"]

class Carrier(BaseModel):
    code: str
    name: str
    max_weight_capacity: int
    status: str

class Shipment(BaseModel):
    carrier_id: int
    order_reference: str
    total_weight: int
    dispatch_date: str
    shift: str

def find_carrier(carrier_id: int):
    for carrier in carriers:
        if carrier["id"] == carrier_id:
            return carrier
    return None

def get_next_id(data):
    if len(data) == 0:
        return 1
    return max(item["id"] for item in data) + 1
def validate_carrier_data(carrier: Carrier, carrier_id: Optional[int] = None):
    code = carrier.code.strip().upper()
    name = carrier.name.strip()
    status = carrier.status.strip().upper()
    if code == "":
        raise HTTPException(status_code=400, detail="Carrier code cannot be empty")

    for item in carriers:
        if item["code"].upper() == code and item["id"] != carrier_id:
            raise HTTPException(status_code=400, detail="Carrier code already exists")

    if name == "" or len(name) < 3:
        raise HTTPException(status_code=400, detail="Carrier name must be at least 3 characters")

    if carrier.max_weight_capacity <= 0:
        raise HTTPException(status_code=400, detail="Max weight capacity must be greater than 0")

    if status not in VALID_STATUS:
        raise HTTPException(status_code=400, detail="Invalid carrier status")
    return {
        "code": code,
        "name": name,
        "max_weight_capacity": carrier.max_weight_capacity,
        "status": status
    }

@app.post("/carriers")
def create_carrier(carrier: Carrier):
    valid_carrier = validate_carrier_data(carrier)

    new_carrier = {
        "id": get_next_id(carriers),
        "code": valid_carrier["code"],
        "name": valid_carrier["name"],
        "max_weight_capacity": valid_carrier["max_weight_capacity"],
        "status": valid_carrier["status"]
    }
    carriers.append(new_carrier)
    return new_carrier

@app.get("/carriers")
def get_carriers(
    keyword: Optional[str] = None,
    status: Optional[str] = None,
    min_weight: Optional[int] = None
):
    result = carriers

    if keyword is not None and keyword.strip() != "":
        keyword_lower = keyword.strip().lower()
        result = [
            carrier for carrier in result
            if keyword_lower in carrier["code"].lower()
            or keyword_lower in carrier["name"].lower()
        ]
        
    if status is not None and status.strip() != "":
        status_upper = status.strip().upper()
        if status_upper not in VALID_STATUS:
            raise HTTPException(status_code=400, detail="Invalid carrier status")
        result = [
            carrier for carrier in result
            if carrier["status"] == status_upper
        ]
    if min_weight is not None:
        if min_weight < 0:
            raise HTTPException(status_code=400, detail="Min weight must be greater than or equal to 0")
        result = [
            carrier for carrier in result
            if carrier["max_weight_capacity"] >= min_weight
        ]
    return result

@app.get("/carriers/{carrier_id}")
def get_carrier_detail(carrier_id: int):
    carrier = find_carrier(carrier_id)
    if carrier is None:
        raise HTTPException(status_code=404, detail="Carrier not found")
    return carrier

@app.put("/carriers/{carrier_id}")
def update_carrier(carrier_id: int, carrier: Carrier):
    old_carrier = find_carrier(carrier_id)
    if old_carrier is None:
        raise HTTPException(status_code=404, detail="Carrier not found")
    valid_carrier = validate_carrier_data(carrier, carrier_id)
    old_carrier["code"] = valid_carrier["code"]
    old_carrier["name"] = valid_carrier["name"]
    old_carrier["max_weight_capacity"] = valid_carrier["max_weight_capacity"]
    old_carrier["status"] = valid_carrier["status"]
    return old_carrier

@app.delete("/carriers/{carrier_id}")
def delete_carrier(carrier_id: int):
    carrier = find_carrier(carrier_id)
    if carrier is None:
        raise HTTPException(status_code=404, detail="Carrier not found")
    carriers.remove(carrier)
    return {
        "message": "Delete carrier successfully",
        "deleted_carrier": carrier
    }

@app.post("/shipments")
def create_shipment(shipment: Shipment):
    carrier = find_carrier(shipment.carrier_id)
    if carrier is None:
        raise HTTPException(status_code=404, detail="Carrier not found")

    if carrier["status"] != "ACTIVE":
        raise HTTPException(status_code=400, detail="Carrier is not active")

    order_reference = shipment.order_reference.strip()
    if order_reference == "":
        raise HTTPException(status_code=400, detail="Order reference cannot be empty")

    if shipment.total_weight <= 0:
        raise HTTPException(status_code=400, detail="Total weight must be greater than 0")

    if shipment.total_weight > carrier["max_weight_capacity"]:
        raise HTTPException(status_code=400, detail="Total weight exceeds carrier capacity")

    shift = shipment.shift.strip().upper()
    if shift not in VALID_SHIFT:
        raise HTTPException(status_code=400, detail="Invalid shift")

    dispatch_date = shipment.dispatch_date.strip()
    if dispatch_date == "":
        raise HTTPException(status_code=400, detail="Dispatch date cannot be empty")

    for item in shipments:
        if (
            item["carrier_id"] == shipment.carrier_id
            and item["dispatch_date"] == dispatch_date
            and item["shift"] == shift
        ):
            raise HTTPException(
                status_code=400,
                detail="Carrier already has a shipment in this date and shift"
            )
    new_shipment = {
        "id": get_next_id(shipments),
        "carrier_id": shipment.carrier_id,
        "order_reference": order_reference,
        "total_weight": shipment.total_weight,
        "dispatch_date": dispatch_date,
        "shift": shift
    }
    shipments.append(new_shipment)
    return new_shipment

@app.get("/shipments")
def get_shipments():
    return shipments