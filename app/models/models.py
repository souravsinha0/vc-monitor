from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, Text, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime

Base = declarative_base()

class Room(Base):
    __tablename__ = 'room'
    #id = Column(Integer, primary_key=True, autoincrement=True)
    id = Column(String(512), primary_key=True)
    name = Column(String(256), nullable=False)
    location = Column(String(256))
    ip_address = Column(String(256))
    workspace_id = Column(String(256), unique=True)
    health_check_enabled = Column(Boolean, default=True)
    test_call_enabled = Column(Boolean, default=True)
    health_check_time = Column(String(10), default='06:00')
    test_call_time = Column(String(10), default='07:00')
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Alert(Base):
    __tablename__ = 'alert'
    id = Column(Integer, primary_key=True, autoincrement=True)
    room_id = Column(String(512), ForeignKey('room.id'), nullable=False)
    room_name = Column(String(256))
    timestamp = Column(DateTime, default=datetime.utcnow)
    alert_type = Column(String(256))
    severity = Column(String(100))
    title = Column(String(512))
    description = Column(Text)
    status = Column(String(100), default='open')

class HealthCheck(Base):
    __tablename__ = 'health_check'
    id = Column(Integer, primary_key=True, autoincrement=True)
    room_id = Column(String(512), ForeignKey('room.id'), nullable=False)
    room_name = Column(String(256))
    timestamp = Column(DateTime, default=datetime.utcnow)
    status = Column(String(100))
    # camera_status = Column(String(20))
    # microphone_status = Column(String(20))
    # network_status = Column(String(20))
    # speaker_status = Column(String(20))
    device_statuses = Column(Text)
    software_version = Column(String(50))
    uptime_hours = Column(Float)
    temperature = Column(Float)
    error_message = Column(Text)
    ambient_noise = Column(Float, default=0.0)

class TestCall(Base):
    __tablename__ = 'test_call'
    id = Column(Integer, primary_key=True, autoincrement=True)
    room_id = Column(String(512), ForeignKey('room.id'), nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)
    call_id = Column(Integer)
    duration_seconds = Column(Integer)
    status = Column(String(20))
    packet_loss_percent = Column(Float)
    jitter = Column(Float)
    latency = Column(Float)
    resolution = Column(String(20))
    frame_rate = Column(Integer)
    audio_quality = Column(String(20))
    video_quality = Column(String(20))
    error_message = Column(Text)
    api_metadata = Column(Text)
