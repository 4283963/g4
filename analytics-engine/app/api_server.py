import os
import json
import logging
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware

from .fault_traceback_service import fault_traceback_service
from .redis_client import redis_client

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Analytics Engine API",
    description="Fault traceback and analytics engine API",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class TracebackRequest(BaseModel):
    device_id: str
    duration_minutes: int = 5


@app.post("/fault/traceback")
async def trigger_traceback(request: TracebackRequest):
    try:
        result = fault_traceback_service.request_analysis(
            request.device_id,
            request.duration_minutes
        )
        return result
    except Exception as e:
        logger.error(f"Error triggering traceback: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/fault/status/{device_id}")
async def get_status(device_id: str):
    try:
        status = fault_traceback_service.get_analysis_status(device_id)
        if not status:
            return {"device_id": device_id, "status": "not_found"}
        return status
    except Exception as e:
        logger.error(f"Error getting status: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/fault/history/{device_id}")
async def get_history(device_id: str, limit: int = 10):
    try:
        history = fault_traceback_service.get_analysis_history(device_id, limit)
        return {"device_id": device_id, "history": history}
    except Exception as e:
        logger.error(f"Error getting history: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "analytics-engine"}


def start_api_server():
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="warning")
