from fastapi import FastAPI, HTTPException, Query, status
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import date

app = FastAPI()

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

class CarrierModel(BaseModel):
    code: str
    name: str = Field(..., min_length=3)
    max_weight_capacity: int = Field(..., gt=0)
    status: str

class ShipmentModel(BaseModel):
    carrier_id: int
    order_reference: str
    total_weight: int = Field(..., gt=0)
    dispatch_date: date
    shift: str

@app.post("/carriers", status_code=201)
def create_carrier(carrier_in: CarrierModel):
    if carrier_in.status not in ["ACTIVE", "INACTIVE", "SUSPENDED"]:
        raise HTTPException(status_code=400, detail="Trạng thái không hợp lệ")
        
    for c in carriers:
        if c["code"].upper() == carrier_in.code.upper():
            raise HTTPException(status_code=400, detail="Mã đối tác vận chuyển đã tồn tại")
    
    new_id = max([c["id"] for c in carriers], default=0) + 1
    new_carrier = carrier_in.dict()
    new_carrier["id"] = new_id
    carriers.append(new_carrier)
    return new_carrier

@app.get("/carriers")
def get_carriers(
    keyword: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    min_weight: Optional[int] = Query(None)
):
    results = carriers
    if keyword:
        kw = keyword.lower()
        results = [c for c in results if kw in c["name"].lower() or kw in c["code"].lower()]
    if status:
        results = [c for c in results if c["status"] == status]
    if min_weight is not None:
        results = [c for c in results if c["max_weight_capacity"] >= min_weight]
    return results

@app.get("/carriers/{carrier_id}")
def get_carrier_by_id(carrier_id: int):
    for c in carriers:
        if c["id"] == carrier_id:
            return c
    raise HTTPException(status_code=404, detail="Không tìm thấy đối tác vận chuyển")

@app.put("/carriers/{carrier_id}")
def update_carrier(carrier_id: int, carrier_in: CarrierModel):
    if carrier_in.status not in ["ACTIVE", "INACTIVE", "SUSPENDED"]:
        raise HTTPException(status_code=400, detail="Trạng thái không hợp lệ")

    for idx, c in enumerate(carriers):
        if c["id"] == carrier_id:
            for other_c in carriers:
                if other_c["id"] != carrier_id and other_c["code"].upper() == carrier_in.code.upper():
                    raise HTTPException(status_code=400, detail="Mã đối tác vận chuyển đã tồn tại")
            
            updated_carrier = carrier_in.dict()
            updated_carrier["id"] = carrier_id
            carriers[idx] = updated_carrier
            return updated_carrier
    raise HTTPException(status_code=404, detail="Không tìm thấy đối tác vận chuyển")

@app.delete("/carriers/{carrier_id}")
def delete_carrier(carrier_id: int):
    for idx, c in enumerate(carriers):
        if c["id"] == carrier_id:
            carriers.pop(idx)
            return {"message": "Xóa đối tác vận chuyển thành công"}
    raise HTTPException(status_code=404, detail="Không tìm thấy đối tác vận chuyển")

@app.post("/shipments", status_code=201)
def create_shipment(shipment_in: ShipmentModel):
    if shipment_in.shift not in ["MORNING", "AFTERNOON", "NIGHT"]:
        raise HTTPException(status_code=400, detail="Ca làm việc không hợp lệ")

    date_str = str(shipment_in.dispatch_date)
    target_carrier = None
    for c in carriers:
        if c["id"] == shipment_in.carrier_id:
            target_carrier = c
            break
            
    if not target_carrier:
        raise HTTPException(status_code=400, detail="Mã Đơn vị vận chuyển không tồn tại")
        
    if target_carrier["status"] != "ACTIVE":
        raise HTTPException(status_code=400, detail="Đối tác vận chuyển hiện không ở trạng thái ACTIVE")
        
    if shipment_in.total_weight > target_carrier["max_weight_capacity"]:
        raise HTTPException(status_code=400, detail="Tổng khối lượng vượt quá tải trọng tối đa của đối tác")
        
    for s in shipments:
        if (s["carrier_id"] == shipment_in.carrier_id and 
            s["dispatch_date"] == date_str and 
            s["shift"] == shipment_in.shift):
            raise HTTPException(status_code=400, detail="Đối tác vận chuyển đã bị trùng lịch làm việc trong ca và ngày này")
            
    new_id = max([s["id"] for s in shipments], default=0) + 1
    new_shipment = shipment_in.dict()
    new_shipment["id"] = new_id
    new_shipment["dispatch_date"] = date_str
    shipments.append(new_shipment)
    return new_shipment

@app.get("/shipments")
def get_shipments():
    return shipments