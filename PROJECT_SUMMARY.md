# VC Monitor - Video Conferencing Room Monitoring System

## Overview
VC Monitor is an automated video conferencing room monitoring tool built with FastAPI and Python. It provides comprehensive monitoring, health checks, and diagnostics for Webex-enabled conference rooms.

## Key Features
- **Room Management**: Create, edit, and manage video conference rooms
- **Health Monitoring**: Automated health checks for room devices and systems
- **Test Calls**: Scheduled test calls to verify room functionality
- **Alert System**: Real-time alerts for room issues and failures
- **Device Diagnosis**: Manual and automated device diagnostics
- **Reporting**: Health reports and test call analytics with CSV export
- **Web Dashboard**: Bootstrap-based responsive UI for monitoring and management

## Technology Stack
- **Backend**: FastAPI (Python web framework)
- **Database**: PostgreSQL with SQLAlchemy ORM
- **Frontend**: HTML templates with Jinja2, Bootstrap 5
- **Scheduling**: APScheduler for automated tasks
- **Integration**: Webex API for room management and test calls
- **Authentication**: Environment-based configuration

## Project Structure
```
vc-monitor/
├── app/
│   ├── controllers/          # API route handlers
│   │   ├── rooms.py         # Room management endpoints
│   │   ├── webex.py         # Webex API integration
│   │   └── alert.py         # Alert management
│   ├── database/            # Database configuration
│   │   ├── database.py      # DB connection setup
│   │   └── db_schema.txt    # Database schema
│   ├── models/              # Data models and schemas
│   │   ├── models.py        # SQLAlchemy models
│   │   ├── schemas.py       # Pydantic schemas
│   │   └── crud.py          # Database operations
│   ├── templates/           # HTML templates
│   │   ├── base.html        # Base template with navigation
│   │   ├── room_create.html # Room creation form
│   │   ├── overview.html    # Dashboard overview
│   │   └── [other templates]
│   ├── helpers/             # Utility functions
│   └── main.py             # FastAPI application entry point
├── logs/                   # Application logs
├── static/                 # Static assets
├── requirements.txt        # Python dependencies
└── .env                   # Environment configuration
```

## Core Components

### Database Models
- **Room**: Conference room details and configuration
- **HealthCheck**: Device health monitoring results
- **TestCall**: Test call metrics and quality data
- **Alert**: System alerts and notifications

### API Endpoints
- **UI Routes** (`/vc/*`): Web interface for room management
- **API Routes** (`/rooms/*`): REST API for programmatic access
- **Health Reports**: `/vc/health-reports`
- **Test Call Reports**: `/vc/testcall-reports`
- **Device Diagnosis**: `/vc/device-diagnosis`

### Key Features
1. **Automated Monitoring**: Scheduled health checks and test calls
2. **Real-time Alerts**: Immediate notifications for room issues
3. **Data Export**: CSV export for reports and analytics
4. **Device Management**: Comprehensive device status tracking
5. **Quality Metrics**: Call quality analysis (latency, jitter, packet loss)

## Configuration
Environment variables required:
- `WEBEX_TOKEN`: Webex API authentication token
- `WEBEX_EMAIL`: Webex account email
- `DATABASE_URL`: PostgreSQL connection string
- Email settings for alert notifications

## Deployment
- Runs on port 8000 by default
- Uses uvicorn ASGI server
- Supports background task scheduling
- PostgreSQL database required

## Current Status
The application is in active development with core functionality implemented for room monitoring, health checks, and reporting. The web interface provides comprehensive management capabilities for video conference room monitoring and diagnostics.