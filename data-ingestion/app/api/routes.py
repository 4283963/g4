from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from typing import List, Dict, Any
import json
import logging
from ..models import VibrationData, DeviceInfo, AnomalyScore, SpectrumData
from ..redis_client import redis_client

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1")

active_connections: List[WebSocket] = []


@router.post("/data", status_code=201)
async def receive_vibration_data(data: VibrationData):
    try:
        data_dict = data.model_dump()
        redis_client.store_vibration_data(data.device_id, data_dict)
        redis_client.update_device_status(data.device_id, "online")

        for connection in active_connections:
            await connection.send_json(data_dict)

        return {"status": "success", "message": "Data received"}
    except Exception as e:
        logger.error(f"Error receiving data: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/data/{device_id}")
async def get_vibration_data(device_id: str, limit: int = 10):
    data = redis_client.get_latest_vibration(device_id, limit)
    return {"device_id": device_id, "data": data}


@router.post("/devices", status_code=201)
async def register_device(device: DeviceInfo):
    try:
        redis_client.register_device(device.model_dump())
        return {"status": "success", "message": "Device registered"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/devices")
async def get_all_devices():
    devices = redis_client.get_all_devices()
    return {"devices": devices}


@router.get("/devices/{device_id}")
async def get_device(device_id: str):
    device = redis_client.get_device(device_id)
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    return device


@router.post("/anomaly", status_code=201)
async def store_anomaly_score(score: AnomalyScore):
    try:
        score_dict = score.model_dump()
        redis_client.store_anomaly_score(score.device_id, score_dict)

        for connection in active_connections:
            await connection.send_json({
                "type": "anomaly",
                "data": score_dict
            })

        return {"status": "success"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/anomaly/{device_id}")
async def get_anomaly_history(device_id: str, limit: int = 50):
    data = redis_client.get_anomaly_history(device_id, limit)
    return {"device_id": device_id, "anomalies": data}


@router.post("/spectrum", status_code=201)
async def store_spectrum_data(spectrum: SpectrumData):
    try:
        spectrum_dict = spectrum.model_dump()
        redis_client.store_spectrum_data(spectrum.device_id, spectrum_dict)

        for connection in active_connections:
            await connection.send_json({
                "type": "spectrum",
                "data": spectrum_dict
            })

        return {"status": "success"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/spectrum/{device_id}")
async def get_spectrum_data(device_id: str, limit: int = 10):
    data = redis_client.get_spectrum_data(device_id, limit)
    return {"device_id": device_id, "spectrum_data": data}


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    active_connections.append(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            logger.debug(f"Received websocket message: {data}")
    except WebSocketDisconnect:
        active_connections.remove(websocket)
        logger.info("WebSocket client disconnected")
