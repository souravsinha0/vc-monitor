# from apscheduler.schedulers.background import BackgroundScheduler
# from app.database.database import SessionLocal
# from app.models.models import Room, HealthCheck, TestCall
# from app.controllers.webex import fetch_room_status, perform_test_call
# from app.models.crud import save_alert
# from datetime import datetime, timedelta
# from app.controllers.alert import create_alert_and_notify
# from threading import Thread


# scheduler = BackgroundScheduler()

# def cron_health():
#     db = SessionLocal()
#     for room in db.query(Room).filter(Room.health_check_enabled == True).all():
#         now = datetime.now().astimezone().strftime("%H:%M")
#         today = datetime.utcnow().date()
#         start = datetime.combine(today, datetime.min.time())
#         end = start + timedelta(days=1)
#         if (int(now.replace(':','')) - int(room.health_check_time.replace(':','')) ) > 0:
#             #today_checks = db.query(HealthCheck).filter(HealthCheck.room_id==room.id, HealthCheck.timestamp >= datetime.utcnow().replace(hour=0,minute=0,second=0, microsecond=0)).count()
#             today_checks = db.query(HealthCheck).filter(HealthCheck.room_id==room.id, HealthCheck.timestamp >= start, HealthCheck.timestamp < end).count()
#             if today_checks == 0:
#                 print(f"Running health check for room {room.name}")
#                 Thread(target=fetch_room_status, args=(room.workspace_id, room), daemon=True).start()
#     db.close()

# def cron_testcall():
#     db = SessionLocal()
#     for room in db.query(Room).filter(Room.test_call_enabled == True).all():
#         now = datetime.now().astimezone().strftime("%H:%M")
#         today = datetime.utcnow().date()
#         start = datetime.combine(today, datetime.min.time())
#         end = start + timedelta(days=1)
#         if ( int(now.replace(':','')) - int(room.test_call_time.replace(':',''))) > 0:
#             today_calls = db.query(TestCall).filter(TestCall.room_id==room.id, TestCall.timestamp >= start, TestCall.timestamp < end).count()
#             if today_calls == 0:
#                 Thread(target=perform_test_call, args=(room.id,), daemon=True).start()
#     db.close()

# def start_background_scheduler():

#     scheduler.add_job(cron_health, trigger="interval", minutes=0.5)
#     scheduler.add_job(cron_testcall, trigger="interval", minutes=0.5)
#     scheduler.start()

# def run_diagnosis_now(room_id: int):
#     from threading import Thread
#     Thread(target=perform_test_call, args=(room_id,), daemon=True).start()
