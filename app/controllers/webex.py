import os
import requests
import time
from datetime import datetime
from app.database.database import SessionLocal
from app.models.models import Room, TestCall, HealthCheck, Alert
from app.controllers.alert import create_alert_and_notify
from dotenv import load_dotenv
import json
from sqlalchemy.orm import Session

from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime, timedelta
from threading import Thread


scheduler = BackgroundScheduler()



load_dotenv()


WEBEX_TOKEN = os.getenv('WEBEX_TOKEN')
WEBEX_EMAIL = os.getenv('WEBEX_EMAIL')
send_alert_flag = os.getenv('SEND_ALERTS', 'true').lower() in ('true', '1', 'yes')

def webex_headers():
    return {"Authorization": f"Bearer {WEBEX_TOKEN}", "Content-Type": "application/json"}

import requests

def create_webex_room(title):
    url = "https://webexapis.com/v1/rooms"
    payload = {
        "title": title
    }
    resp = requests.post(url, headers=webex_headers(), json=payload)
    if resp.ok:
        print(f"webex room created with name {title} and id: {resp.json().get('id')}")
        return resp.json().get('id')  # Contains 'id' and other properties
    else:
        raise Exception(f"Webex Room create failed: {resp.text}")

def update_webex_room(room_id, title):
    url = f"https://webexapis.com/v1/rooms/{room_id}"
    payload = {}
    if title:
        payload["title"] = title
    resp = requests.put(url, headers=webex_headers(), json=payload)
    if resp.ok:
        return resp.json().get('id')
    else:
        raise Exception(f"Webex Room update failed: {resp.text}")



def fetch_devices_from_webex(workspace_id):
    url = "https://webexapis.com/v1/devices"
    params = {'workspaceId': workspace_id}
    response = requests.get(url, headers=webex_headers(), params=params)
    if response.status_code != 200:
        raise Exception(f"Webex devices fetch failed: {response.text}")
    return response.json().get("items", [])

def fetch_roomdesk_device_from_webex(workspace_id):
    # RoomOS device for test calls
    url = "https://webexapis.com/v1/devices"
    params = {'workspaceId': workspace_id, 'type': 'roomdesk'}
    response = requests.get(url, headers=webex_headers(), params=params)
    if response.status_code != 200:
        raise Exception(f"Roomdesk device fetch failed: {response.text}")
    items = response.json().get("items", [])
    return items[0] if items else None

def xapi_status(device_id, name):
    url = "https://webexapis.com/v1/xapi/status/"
    params = {"deviceId": device_id, "name": name}
    response = requests.get(url, headers=webex_headers(), params=params)
    if response.status_code != 200:
        return None
    return response.json().get("result", {})

def xapi_command(device_id, command, arguments=None):
    url = f"https://webexapis.com/v1/xapi/command/{command}"
    payload = {"deviceId": device_id}
    if arguments:
        payload["arguments"] = arguments
    response = requests.post(url, headers=webex_headers(), json=payload)
    if not response.ok:
        return None
    return response.json()


def merge_xapi_dicts(xapi_result):
    """Merges a list of single-key dicts returned by xAPI into one dict."""
    merged = {}
    if isinstance(xapi_result, dict):
        return xapi_result
    elif isinstance(xapi_result, list):
        for entry in xapi_result:
            for k, v in entry.items():
                if k in merged and isinstance(merged[k], dict) and isinstance(v, dict):
                    merged[k].update(v)
                else:
                    merged[k] = v
    return merged

def check_room_occupied(device_id):
    data = xapi_status(device_id, "RoomAnalytics.RoomInUse")
    in_use = data.get("RoomAnalytics", {}).get("RoomInUse") if data else None
    return str(in_use).lower() in ("true", "1", "yes")

def fetch_room_status(workspace_id, room):
    db = SessionLocal()
    devices = fetch_devices_from_webex(workspace_id)
    device_status_list = []
    overall_status = "online"
    issues_detected = False
    sw_version = ""
    uptime_hours = 0.0
    temp = 0.0
    noise = 0.0

    faulty_devices_list = []
    for device in devices:
        status = device.get('connectionStatus', 'unknown')
        device_entry = {
            'id': device.get('id'),
            'displayName': device.get('displayName'),
            'product': device.get('product'),
            'type': device.get('type'),
            'status': status
        }
        if status == 'connected_with_issues':
            device_entry['issues'] = device.get('errorCodes', [])
        device_status_list.append(device_entry)

        if status != "connected":
            issues_detected = True
            overall_status = "issues"
            faulty_device = {
                'product': device.get('product'),
                'type': device.get('type'),
                'status': status
            }
            if status == 'connected_with_issues':
                faulty_device['issues'] = device.get('errorCodes', [])
            faulty_devices_list.append(faulty_device)

        # Get xAPI status for software, uptime, temperature (if RoomOS)
        if device.get('type').lower() == "roomdesk" and status == "connected":
            device_id = device['id']
            #sw = xapi_status(device_id, "SystemUnit.Software.Version")
            xapi_status_res = xapi_status(device_id, "*")
            xapi_data = merge_xapi_dicts(xapi_status_res)

            sw_version = xapi_data.get("SystemUnit", {}).get("Software", {}).get("Version", "")
            uptime_hours = xapi_data.get("SystemUnit", {}).get("Uptime", "")
            temp = float(xapi_data.get("Peripherals",{}).get("ConnectedDevice", [{}])[0].get("RoomAnalytics", {}).get("AmbientTemperature", ""))
            noise = float(xapi_data.get("RoomAnalytics", {}).get("AmbientNoise", {}).get("Level", {}).get("A", 0.0))

           
    # Create and save HealthChecks record
    health_check = HealthCheck(
        room_id=room.id,
        room_name=room.name,
        timestamp=datetime.utcnow(),
        status=overall_status,
        # Save JSON string of devices' statuses
        device_statuses=json.dumps(device_status_list),
        # Store extended info from comp_status
        software_version=sw_version,
        uptime_hours=uptime_hours,
        temperature=temp,
        ambient_noise=noise
    )
    db.add(health_check)
    db.commit()

    # Send alert if any device/report indicates issues
    if overall_status != "online" and issues_detected and send_alert_flag:
        alert_title = f"Health Check Issues in Room: {room.name}"
        alert_desc = f"One or more devices either has issue or offline.\nDetails: {faulty_devices_list}"
        create_alert_and_notify(db, room.id, "Health Check", "high", alert_title, alert_desc, overall_status, room.name)

    print(f"Health check of room : {room.name} is done, status: {overall_status}")
    db.close()
    # Return combined report
    return {
        "status": overall_status,
        "device_statuses": device_status_list
    }

def create_meeting(room):
    try:
        # Ad-hoc meeting for test call, you may need more params
        start = datetime.utcnow()
        end = start + timedelta(minutes=10)
        url = "https://webexapis.com/v1/meetings"
        data = {
            "adhoc": True,
            "roomId": room.id,
            "title": f"VC Automated Test Call {room.name} {start}",
            "start": start.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "end": end.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "hostEmail": WEBEX_EMAIL
        }
        res = requests.post(url, headers=webex_headers(), json=data)
        print(f"Received response of meeting creation status: {res.status_code}, body: {res.text}")
        res.raise_for_status()
        meeting_data =  res.json()
        return meeting_data
    except requests.exceptions.HTTPError as http_err:
        print(f"HTTP error occurred while creating meeting: {http_err}")
    except requests.exceptions.ConnectionError as conn_err:
        print(f"Connection error occurred while creating meeting: {conn_err}")
    except requests.exceptions.Timeout as timeout_err:
        print(f"Timeout error occurred while creating meeting: {timeout_err}")
    except requests.exceptions.RequestException as req_err:
        print(f"Request exception occurred while creating meeting: {req_err}")
    except ValueError as json_err:
        print(f"JSON decode error occurred: {json_err}")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")

    return None

def delete_meeting(meeting_id):
    url = f"https://webexapis.com/v1/meetings/{meeting_id}"
    res = requests.delete(url, headers=webex_headers())
    return res.status_code == 204

def get_meeting_id_from_participants(api_id):
    # Replace with real API call if needed
    url = f"https://webexapis.com/v1/meetingParticipants"
    params = {"meetingId": api_id}
    res = requests.get(url, headers=webex_headers(), params=params)
    if res.ok:
        data = res.json()
        return data.get("id", api_id)
    return ""

def get_meeting_qualities(meeting_id):
    url = "https://analytics.webexapis.com/v1/meeting/qualities"
    params = {"meetingId": meeting_id}
    res = requests.get(url, headers=webex_headers(), params=params)
    return res.json() if res.ok else {}

def extract_quality_metrics(qualities_response):
    # Aggregate metrics
    max_packet_loss = max_jitter = max_latency = 0.0
    resolution = "Unknown"
    for item in qualities_response.get("items", []):
        for stream_type in ['videoIn', 'audioIn', 'shareIn']:
            for stream in item.get(stream_type, []):
                if stream.get("packetLoss"): max_packet_loss = max(max_packet_loss, max(stream.get("packetLoss"))) 
                if stream.get("jitter"): max_jitter = max(max_jitter, max(stream.get("jitter")))
                if stream.get("latency"): max_latency = max(max_latency, max(stream.get("latency")))
                if stream.get("resolutionHeight"): resolution = f"Height:{max(stream.get('resolutionHeight'))}"
    return dict(packet_loss=max_packet_loss, jitter=max_jitter, latency=max_latency, resolution=resolution)

def save_testcall_status(room_id, call_id, status, duration, metrics, error_msg):
    db = SessionLocal()
    today = datetime.utcnow().date()
    start = datetime.combine(today, datetime.min.time())
    end = start + timedelta(days=1)
    last_call = db.query(TestCall).filter(TestCall.room_id==room_id, TestCall.timestamp >= start, TestCall.timestamp < end).first()
    if last_call:
        last_call.timestamp = datetime.utcnow()
        last_call.call_id=call_id,
        last_call.duration_seconds=duration,
        last_call.status=status
        if error_msg:
            last_call.error_message = error_msg
        if metrics:
            last_call.packet_loss_percent = metrics.get('packet_loss', 0.0)
            last_call.jitter = metrics.get('jitter', 0.0)
            last_call.latency = metrics.get('latency', 0.0)
            last_call.resolution = metrics.get('resolution')
            if error_msg is None:
                last_call.error_message="" if last_call.packet_loss_percent > 5 else "High packet loss"
        db.add(last_call)
    else:
        test_call_rec = TestCall(
            room_id=room_id,
            timestamp=datetime.utcnow(),
            call_id=call_id,
            duration_seconds=duration,
            status=status
        )
        if error_msg:
            test_call_rec.error_message = error_msg
        if metrics:
            test_call_rec.packet_loss_percent = metrics.get('packet_loss', 0.0)
            test_call_rec.jitter = metrics.get('jitter', 0.0)
            test_call_rec.latency = metrics.get('latency', 0.0)
            test_call_rec.resolution = metrics.get('resolution')
            if error_msg is None:
                test_call_rec.error_message="" if test_call_rec.packet_loss_percent > 5 else "High packet loss"

        db.add(test_call_rec)
    db.commit()
    db.close()


def fetch_test_call_status(room_id, call_id, meeting_id, room_name):
    db = SessionLocal()
    meeting_id = get_meeting_id_from_participants(meeting_id)
    qualities = get_meeting_qualities(meeting_id)
    if qualities is None:
        save_testcall_status(room_id, call_id, "has issue", 0, None, f"Test call was successful but no call metrics report was found for Room - {room_name} .")
        create_alert_and_notify(db, room_id, "Test Call", "high", "Test Call Report Generation Failed", "Couldn't generate the test call quality report as quality metrics api failed.", "failed", room_name)
        db.close()
        return
    print(f"Fetched meeting qualities: {qualities}")
    metrics = extract_quality_metrics(qualities)
    if metrics is None:
        save_testcall_status(room_id, call_id, "has issue", 0, None, f"Test call was successful but no call metrics report was found for Room - {room_name} .")
        create_alert_and_notify(db, room_id, "Test Call", "high", "Test Call Report Generation Failed", "Couldn't generate the test call quality report as quality metrics object parsing failed.", "failed", room_name)
        db.close()
        return
    print(f"parsed metrics : {metrics}")

    save_testcall_status(room_id, call_id, "completed", 120, metrics, None)
    
    if metrics.get('packet_loss') > 5.0:
        create_alert_and_notify(db, room_id, "Test Call", "high", "Call Quality Issue", "High packet loss detected", "issue", room_name)
    delete_meeting(meeting_id)
    db.close()

def disconnect_call_job(device_id, call_id, room_id, meeting_id, room_name):
    # Actually disconnect the call
    xapi_command(device_id, "Call.Disconnect", {"CallId": call_id})
    print(f"Disconnected callId {call_id} for room {room_name}")
    
    # Now, optionally, schedule the metrics retrieval for +8.5min more
    scheduler.add_job(
        fetch_test_call_status,
        'date',
        run_date=datetime.now().astimezone() + timedelta(seconds=520),
        args=[room_id, call_id, meeting_id, room_name]
    )
    print("Scheduled jobs after disconnection:", scheduler.get_jobs())


def perform_test_call(room_id):
    db = SessionLocal()
    room = db.query(Room).get(room_id)
    if not room:
        return
    device = fetch_roomdesk_device_from_webex(room.workspace_id)
    #print(f"test call room device resp: {device}")
    if not device:
        save_testcall_status(room_id, 0, "failed", 0, None, f"Device issue with Room - {room.name}.")
        create_alert_and_notify(db, room.id, "Test Call", "high", "Test Call Failed", "Issue with Room Device", "failed", room.name)        
        db.close()
        return
    isOccupied = check_room_occupied(device.get('id'))
    print(f"val of room isOccupied: {isOccupied}")
    
    if isOccupied:
        save_testcall_status(room_id, 0, "failed", 0, None, f"Room - {room.name} is already occupied")
        create_alert_and_notify(db, room.id, "Test Call", "medium", "Test Call Skipped", "Room occupied", "failed", room.name)        
        db.close()
        return
    
    meeting = create_meeting(room)
    if not meeting.get('id'):
        save_testcall_status(room_id, 0, "failed", 0, None, f"Test meeting creation failed for Room - {room.name} .")
        create_alert_and_notify(db, room.id, "Test Call", "high", "Test Call Failed", "Test meeting couldn't be created", "failed", room.name)
        db.close()
        return
    
    db.close()
    print(f"Test meeting has been created with id : {meeting.get('id')} for room {room.name}")
    sip_address = meeting["sipAddress"]
    dial_res = xapi_command(device['id'], "Dial", {"Number": sip_address})
    call_id = dial_res.get("result", {}).get("CallId") if dial_res else None
    if call_id:
        save_testcall_status(room_id, call_id, "initiated", 0, None, None)
        print(f"Test call connected for room {room.name} with callId : {call_id}")
        # Schedule disconnect after 120 seconds
        scheduler.add_job(
            disconnect_call_job,
            'date',
            run_date=datetime.now().astimezone() + timedelta(seconds=120),
            args=[device.get('id'), call_id, room_id, meeting.get("id"), room.name]
        )
        print("Scheduled jobs after call connect:", scheduler.get_jobs())    


#-------------- scheduler.py ---------------

def cron_health():
    db = SessionLocal()
    for room in db.query(Room).filter(Room.health_check_enabled == True).all():
        now = datetime.now().astimezone().strftime("%H:%M")
        today = datetime.utcnow().date()
        start = datetime.combine(today, datetime.min.time())
        end = start + timedelta(days=1)
        if (int(now.replace(':','')) - int(room.health_check_time.replace(':','')) ) > 0:
            #today_checks = db.query(HealthCheck).filter(HealthCheck.room_id==room.id, HealthCheck.timestamp >= datetime.utcnow().replace(hour=0,minute=0,second=0, microsecond=0)).count()
            today_checks = db.query(HealthCheck).filter(HealthCheck.room_id==room.id, HealthCheck.timestamp >= start, HealthCheck.timestamp < end).count()
            if today_checks == 0:
                print(f"Running health check for room {room.name}")
                Thread(target=fetch_room_status, args=(room.workspace_id, room), daemon=True).start()
    db.close()

def cron_testcall():
    db = SessionLocal()
    for room in db.query(Room).filter(Room.test_call_enabled == True).all():
        now = datetime.now().astimezone().strftime("%H:%M")
        today = datetime.utcnow().date()
        start = datetime.combine(today, datetime.min.time())
        end = start + timedelta(days=1)
        if ( int(now.replace(':','')) - int(room.test_call_time.replace(':',''))) > 0:
            today_calls = db.query(TestCall).filter(TestCall.room_id==room.id, TestCall.timestamp >= start, TestCall.timestamp < end).count()
            if today_calls == 0:
                Thread(target=perform_test_call, args=(room.id,), daemon=True).start()
    db.close()

def start_background_scheduler():

    scheduler.add_job(cron_health, trigger="interval", minutes=0.5)
    scheduler.add_job(cron_testcall, trigger="interval", minutes=1)
    scheduler.start()

def run_diagnosis_now(room_id: int):
    from threading import Thread
    Thread(target=perform_test_call, args=(room_id,), daemon=True).start()
