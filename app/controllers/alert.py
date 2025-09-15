import os
import smtplib
from email.mime.text import MIMEText
from sqlalchemy.orm import Session
from app.models.models import Alert, Room
from dotenv import load_dotenv

load_dotenv()


EMAIL_SENDER = os.getenv("EMAIL_SENDER")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD")
EMAIL_RECEIVER = os.getenv("EMAIL_RECEIVER")

def send_alert(room_name: str, alert_title: str, alert_description: str):
    try:
        subject = f"Alert: {alert_title}"
        body = f"An alert has been generated.\n\nTitle: {alert_title}\nRoom: {room_name}\nDetails:\n{alert_description}"
        msg = MIMEText(body)
        msg['Subject'] = subject
        msg['From'] = EMAIL_SENDER
        msg['To'] = EMAIL_RECEIVER

        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(EMAIL_SENDER, EMAIL_PASSWORD)
        server.sendmail(EMAIL_SENDER, [EMAIL_RECEIVER], msg.as_string())
        server.quit()
    except Exception as e:
        print(f"Failed to send alert email: {e}")


from fastapi import BackgroundTasks

def create_alert_and_notify(
    db: Session,
    room_id: str,
    alert_type: str,
    severity: str,
    title: str,
    description: str,
    status: str = "open",
    room_name: str = "Unknown Room"
):
    alert = Alert(
        room_id=room_id,
        alert_type=alert_type,
        severity=severity,
        title=title,
        description=description,
        status=status,
        room_name=room_name
    )
    db.add(alert)
    db.commit()
    db.refresh(alert)

    # Fetch room name for email context
    # room = db.query(Room).filter(Room.id == room_id).first()
    # room_name = room.name if room else "Unknown Room"

    # Send alert email asynchronously (to not block response)
    send_alert(room_name, title, description)

    return alert
