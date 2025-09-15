from app.models.models import Room, Alert, HealthCheck, TestCall
from sqlalchemy.orm import Session
from datetime import datetime
import io
import csv
import json

def create_room(db: Session, room_data):
    db_room = Room(**room_data.dict())
    db.add(db_room)
    db.commit()
    db.refresh(db_room)
    return db_room

def get_room(db: Session, room_id):
    return db.query(Room).get(room_id)

def update_room(db: Session, room_id, room_data):
    db.query(Room).filter(Room.id == room_id).update(room_data.dict())
    db.commit()
    return get_room(db, room_id)

def delete_room(db: Session, room_id):
    db.query(Room).filter(Room.id == room_id).delete()
    db.commit()

def list_rooms(db: Session):
    return db.query(Room).all()

def get_overview(db: Session, page: int):
    return db.query(Room).order_by(Room.created_at.desc()).offset((page-1)*20).limit(20).all()

def get_health_reports(db: Session, page: int, size=20):
    reports = db.query(HealthCheck).order_by(HealthCheck.timestamp.desc()).offset((page-1)*size).limit(size).all()
    for report in reports:
        if report.device_statuses:
            try:
                report.device_statuses = json.loads(report.device_statuses)
            except json.JSONDecodeError:
                report.device_statuses = []  # fallback to empty list if invalid
        else:
            report.device_statuses = []  # fallback if null/empty
    return reports


def get_testcall_reports(db: Session, page: int, size=20):
    return db.query(TestCall).order_by(TestCall.timestamp.desc()).offset((page-1)*size).limit(size).all()

def get_alerts(db: Session, page: int, size=20):
    return db.query(Alert).order_by(Alert.timestamp.desc()).offset((page-1)*size).limit(size).all()

# def export_health_csv(db: Session):
#     output = io.StringIO()
#     writer = csv.writer(output)
#     writer.writerow(['ID', 'Room', 'Timestamp', 'Status', 'Details'])
#     for h in db.query(HealthCheck).all():
#         writer.writerow([h.id, h.room_name, h.timestamp, h.status, h.device_statuses])
#     output.seek(0)
#     return output

def export_health_csv(db: Session):
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['ID', 'Room', 'Timestamp', 'Status', 'Details'])

    for h in db.query(HealthCheck).all():
        # Parse device_statuses if it's a JSON string
        try:
            devices = json.loads(h.device_statuses) if isinstance(h.device_statuses, str) else h.device_statuses
        except json.JSONDecodeError:
            devices = []
        
        # Extract required fields from each device
        details_list = []
        for device in devices:
            product = device.get('product', '')
            type_ = device.get('type', '')
            status = device.get('status', '')
            error_codes = device.get('errorCodes', '')  # May not exist in some devices
            
            detail = f"Product: {product}, Type: {type_}, Status: {status}"
            if error_codes:
                detail += f", ErrorCodes: {error_codes}"
            details_list.append(detail)
        
        # Join all device details into one string separated by semicolons
        details = " | ".join(details_list)
        
        writer.writerow([h.id, h.room_name, h.timestamp, h.status, details])

    output.seek(0)
    return output

def export_testcall_csv(db: Session):
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['ID', 'Room', 'Timestamp', 'Status', 'Packet Loss', 'Jitter', 'Latency', 'Resolution', 'Error'])
    for t in db.query(TestCall).all():
        writer.writerow([t.id, t.room_id, t.timestamp, t.status, t.packet_loss_percent, t.jitter, t.latency, t.resolution, t.error_message])
    output.seek(0)
    return output

def save_alert(db: Session, room_id:int, type_:str, sev:str, title:str, desc:str):
    alert = Alert(room_id=room_id, timestamp=datetime.utcnow(), alert_type=type_, severity=sev, title=title, description=desc)
    db.add(alert)
    db.commit()
