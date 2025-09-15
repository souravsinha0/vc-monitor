from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class RoomCreate(BaseModel):
    id: str
    name: str
    location: Optional[str] = None
    ip_address: Optional[str] = None
    workspace_id: str
    health_check_enabled: bool = True
    test_call_enabled: bool = True
    health_check_time: str = "06:00"
    test_call_time: str = "07:00"

class RoomRead(RoomCreate):
    id: int
    created_at: datetime

class AlertRead(BaseModel):
    id: int
    room_id: int
    timestamp: datetime
    title: str
    description: str
    status: str

class HealthCheckRead(BaseModel):
    id: int
    room_id: int
    timestamp: datetime
    status: str

class TestCallRead(BaseModel):
    id: int
    room_id: int
    timestamp: datetime
    status: str
