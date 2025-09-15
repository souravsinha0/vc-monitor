import os
from fastapi import FastAPI, Request, Depends, Form, HTTPException, status
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from starlette.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from app.helpers.my_logger import get_logger
from fastapi.responses import JSONResponse, HTMLResponse
from fastapi.exceptions import RequestValidationError
from collections import defaultdict
from fastapi.encoders import jsonable_encoder
import uvicorn
import sys
from app.controllers.webex import start_background_scheduler
from app.controllers.rooms import ui_router, api_router

load_dotenv()

app = FastAPI(
    title="Automated VC Monitor",
    description="""
    Automated VC Monitoring tool.
    """,
    version="0.1"
)
#templates = Jinja2Templates(directory="app/templates")
# app.mount("/static", StaticFiles(directory="static"), name="static")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(ui_router)
app.include_router(api_router)
logger= get_logger()





@app.exception_handler(RequestValidationError)
async def custom_form_validation_error(request, exc):
    reformatted_message = defaultdict(list)
    for pydantic_error in exc.errors():
        loc, msg = pydantic_error["loc"], pydantic_error["msg"]
        filtered_loc = loc[1:] if loc[0] in ("body", "query", "path") else loc
        field_string = ".".join(filtered_loc)  # nested fields with dot-notation
        reformatted_message[field_string].append(msg)

    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content=jsonable_encoder(
            {"detail": "Invalid request", "errors": reformatted_message}
        ),
    )

async def unhandled_exception_handler(request: Request, exc: Exception):
    """
    This middleware will log all unhandled exceptions.
    Unhandled exceptions are all exceptions that are not HTTPExceptions or RequestValidationErrors.
    """
    host = getattr(getattr(request, "client", None), "host", None)
    port = getattr(getattr(request, "client", None), "port", None)
    exception_type, exception_value, exception_traceback = sys.exc_info()
    exception_name = getattr(exception_type, "__name__", None)
    print(sys.exc_info)
    logger.error(
        f'{host}:{port} - "{request.method}" 500 Internal Server Error <{exception_name}: {exception_value}>'
    )
    return JSONResponse(content={"message": "Internal Server Error."}, status_code=500)

app.add_exception_handler(Exception, unhandled_exception_handler)


def receive_signal(signalNumber, frame):
    try:
        print('Received:', signalNumber)
        sys.exit()
    except Exception:
        pass
 
@app.on_event("shutdown")
async def shutdown_event():
    # Clean up tasks here
    pass


@app.on_event("startup")
async def startup_event():
    import signal
    signal.signal(signal.SIGINT, receive_signal)
    # startup tasks
    start_background_scheduler()


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)