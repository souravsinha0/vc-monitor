import os
from fastapi import FastAPI, Request, Depends, Form, HTTPException, APIRouter
from fastapi.responses import HTMLResponse, StreamingResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from dotenv import load_dotenv
from app.models import crud, schemas
from app.database.database import get_db
from fastapi.staticfiles import StaticFiles
from app.controllers.webex import create_webex_room, update_webex_room, perform_test_call, run_diagnosis_now
from typing import List
from threading import Thread
import json


api_router = APIRouter(
    prefix="/rooms",
    tags=["VC Monitor 1.0 API"],
    #dependencies=[Depends(get_api_key)]
)
ui_router = APIRouter(
    prefix="/vc",
    tags=["VC Monitor 1.0 API"],
    #dependencies=[Depends(get_api_key)]
)

load_dotenv()

# ----------------- UI Endpoints -------------------- #

templates = Jinja2Templates(directory="app/templates")
ui_router.mount("/static", StaticFiles(directory="static"), name="static")

@ui_router.get("/home", response_class=HTMLResponse)
async def base(request: Request):
    return templates.TemplateResponse("base.html", {"request": request})


@ui_router.get("/room/create", response_class=HTMLResponse)
def create_room_form(request: Request):
    return templates.TemplateResponse("room_create.html", {"request": request})

@ui_router.get("/room/{room_id}/edit", response_class=HTMLResponse)
def edit_room_form(room_id: int, request: Request, db: Session = Depends(get_db)):
    room = crud.get_room(db, room_id)
    return templates.TemplateResponse("room_edit.html", {"request": request, "room": room})

@ui_router.get("/room/overview", response_class=HTMLResponse)
def room_overview(request: Request, db: Session = Depends(get_db), page: int = 1):
    rooms = crud.list_rooms(db)
    reports = crud.get_overview(db, page)
    return templates.TemplateResponse("overview.html", {"request": request, "rooms": rooms, "reports": reports, "page": page})

@ui_router.get("/health-reports", response_class=HTMLResponse)
def health_reports(request: Request, db: Session = Depends(get_db), page: int = 1):
    reports = crud.get_health_reports(db, page)
    return templates.TemplateResponse("health.html", {"request": request, "reports": reports, "page": page})

@ui_router.get("/testcall-reports", response_class=HTMLResponse)
def testcall_reports(request: Request, db: Session = Depends(get_db), page: int = 1):
    reports = crud.get_testcall_reports(db, page)
    return templates.TemplateResponse("testcall.html", {"request": request, "reports": reports, "page": page})

@ui_router.get("/alerts", response_class=HTMLResponse)
def alerts(request: Request, db: Session = Depends(get_db), page: int = 1):
    alerts = crud.get_alerts(db, page)
    return templates.TemplateResponse("alert_list.html", {"request": request, "alerts": alerts, "page": page})

@ui_router.get("/device-diagnosis")
async def device_diagnosis_ui(request: Request, db: Session = Depends(get_db)):
    rooms = crud.list_rooms(db)
    return templates.TemplateResponse("device_diagnosis.html", {"request": request, "rooms": rooms})

@ui_router.post("/device-diagnosis")
async def device_diagnosis_form(request: Request, room_id: str = Form(None), db: Session = Depends(get_db)):
    if room_id:
        Thread(target=perform_test_call, args=(room_id,), daemon=True).start()
    return templates.TemplateResponse("device_diagnosis.html", {"request": request, "message": "Diagnosis triggered", "rooms": crud.list_rooms(db)})

@ui_router.get("/room/management", response_class=HTMLResponse)
def manage_rooms(request: Request, db: Session = Depends(get_db)):
    rooms = crud.list_rooms(db)
    return templates.TemplateResponse("room_management.html", {"request": request, "rooms": rooms})


# ----------------- API Endpoints -------------------- #


@api_router.post("/")
def create_room(request: Request, db: Session = Depends(get_db),
                name: str = Form(...), location: str = Form(""),
                ip_address: str = Form(""), workspace_id: str = Form(...),
                health_check_enabled: bool = Form(False),
                test_call_enabled: bool = Form(False),
                health_check_time: str = Form(...), test_call_time: str = Form(...)):
    
    # Extract time string hh:mm from datetime-local input
    # health_check_time = datetime.fromisoformat(health_check_datetime).strftime('%H:%M')
    # test_call_time = datetime.fromisoformat(test_call_datetime).strftime('%H:%M')
    try:
        webex_room_id = create_webex_room(name)
        room_in = schemas.RoomCreate(
            id=webex_room_id, name=name, location=location, ip_address=ip_address, workspace_id=workspace_id,
            health_check_enabled=health_check_enabled, test_call_enabled=test_call_enabled,
            health_check_time=health_check_time, test_call_time=test_call_time
        )
        room = crud.create_room(db, room_in)
    except Exception as e:
        print(f"Error in creating room : {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    return room

@api_router.put("/{room_id}")
def update_room(room_id: int, request: Request, db: Session = Depends(get_db),
                name: str = Form(...), location: str = Form(""),
                ip_address: str = Form(""), workspace_id: str = Form(...),
                health_check_enabled: bool = Form(False),
                test_call_enabled: bool = Form(False),
                health_check_time: str = Form(...), test_call_time: str = Form(...)):
    
    existing_room = crud.get_room(db, room_id)
    if not existing_room:
        raise HTTPException(status_code=404, detail="Room not found")

    if existing_room.name != name:
        try:
            update_webex_room(existing_room.id, name)
        except Exception as e:
            raise HTTPException(status_code=500, details=str(e))
        
    room_in = schemas.RoomCreate(
        name=name, location=location, ip_address=ip_address, workspace_id=workspace_id,
        health_check_enabled=health_check_enabled, test_call_enabled=test_call_enabled,
        health_check_time=health_check_time, test_call_time=test_call_time
    )
    updated_room = crud.update_room(db, room_id, room_in)
    return updated_room

@api_router.delete("/{room_id}")
def delete_room(room_id: int, db: Session = Depends(get_db)):
    crud.delete_room(db, room_id)
    return RedirectResponse("/", status_code=303)


@api_router.get("/export/health")
def export_health(db: Session = Depends(get_db)):
    csv = crud.export_health_csv(db)
    return StreamingResponse(csv, media_type='text/csv', headers={"Content-Disposition":"attachment;filename=health.csv"})

@api_router.get("/export/testcall")
def export_testcall(db: Session = Depends(get_db)):
    csv = crud.export_testcall_csv(db)
    return StreamingResponse(csv, media_type='text/csv', headers={"Content-Disposition":"attachment;filename=testcalls.csv"})

@api_router.post("/diagnosis/{room_id}")
def manual_diagnose(room_id: int, db: Session = Depends(get_db)):
    run_diagnosis_now(room_id)
    return "Diagnosis Triggered"




# Render device health page
# @router.get("/devices")
# def device_health_list(request: Request, db: Session = Depends(get_db)):
#     # Query device health info from DB or API
#     devices = db.query(Device).all()  # Adapt fields if needed
#     return templates.TemplateResponse("device_health.html", {"request": request, "devices": devices})

# # Render call metrics page
# @router.get("/call-metrics")
# def call_metrics_list(request: Request, db: Session = Depends(get_db)):
#     # Query recent call metrics from DB logs
#     calls = db.query(Log).order_by(Log.timestamp.desc()).limit(50).all()
#     return templates.TemplateResponse("call_metrics.html", {"request": request, "calls": calls})

# # Render workspaces
# @router.get("/workspaces")
# def workspace_list(request: Request):
#     try:
#         workspaces = fetch_workspaces_from_webex()
#     except Exception:
#         workspaces = []
#     return templates.TemplateResponse("workspaces.html", {"request": request, "workspaces": workspaces})

