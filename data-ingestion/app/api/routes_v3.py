from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect, Query, Header
from fastapi.responses import StreamingResponse, Response
from typing import List, Dict, Any, Optional, AsyncGenerator
import numpy as np
import msgpack
import orjson
import gzip
import io
import logging
from ..redis_client import redis_client

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v3")


def downsample_1d(data: List[float], target_points: int) -> List[float]:
    if len(data) <= target_points:
        return data
    
    arr = np.array(data)
    factor = len(arr) // target_points
    if factor <= 1:
        return data
    
    trimmed_len = (len(arr) // factor) * factor
    arr_trimmed = arr[:trimmed_len]
    return arr_trimmed.reshape(-1, factor).mean(axis=1).tolist()


def downsample_spectrum(spectrum: Dict[str, Any], max_freq_points: int = 200) -> Dict[str, Any]:
    result = {
        'device_id': spectrum['device_id'],
        'timestamp': spectrum['timestamp']
    }
    
    if 'frequencies' in spectrum:
        result['frequencies'] = downsample_1d(spectrum['frequencies'], max_freq_points)
    
    for key in ['x_magnitude', 'y_magnitude', 'z_magnitude', 'combined_magnitude']:
        if key in spectrum:
            result[key] = downsample_1d(spectrum[key], max_freq_points)
    
    return result


def compress_data(data: Any, accept_encoding: str = '') -> tuple[bytes, str]:
    packed = msgpack.packb(data, use_bin_type=True)
    
    if 'gzip' in accept_encoding.lower():
        compressed = gzip.compress(packed, compresslevel=6)
        return compressed, 'gzip'
    
    return packed, 'identity'


@router.get("/spectrum/spatial-topology")
async def get_spatial_topology(
    max_points: int = Query(200, ge=50, le=1000, description="每个频谱的最大频率点数"),
    max_devices: int = Query(10000, ge=100, le=50000, description="最大设备数"),
    stream: bool = Query(True, description="是否启用流式响应"),
    accept_encoding: Optional[str] = Header(None)
):
    try:
        device_ids = redis_client.get_all_devices()[:max_devices]
        
        if not device_ids:
            return {"devices": [], "total_count": 0}
        
        if stream:
            async def generate() -> AsyncGenerator[bytes, None]:
                yield b'{"devices":['
                
                for i, device_id in enumerate(device_ids):
                    try:
                        spectrum_list = redis_client.get_spectrum_data(device_id, limit=1)
                        anomaly_list = redis_client.get_anomaly_history(device_id, limit=1)
                        device_info = redis_client.get_device(device_id)
                        
                        if spectrum_list:
                            spectrum = downsample_spectrum(spectrum_list[0], max_points)
                            
                            if anomaly_list:
                                spectrum['anomaly_score'] = anomaly_list[0].get('score', 0)
                                spectrum['anomaly_level'] = anomaly_list[0].get('level', 'normal')
                            
                            if device_info:
                                spectrum['device_info'] = {
                                    'name': device_info.get('name', device_id),
                                    'type': device_info.get('type', 'unknown'),
                                    'location': device_info.get('location', '{}'),
                                    'status': device_info.get('status', 'online')
                                }
                            
                            chunk = orjson.dumps(spectrum)
                            if i > 0:
                                yield b','
                            yield chunk
                    
                    except Exception as e:
                        logger.warning(f"Error processing device {device_id}: {e}")
                        continue
                
                yield b'],"total_count":' + str(len(device_ids)).encode() + b'}'
            
            return StreamingResponse(
                generate(),
                media_type="application/json",
                headers={
                    "X-Stream-Enabled": "true",
                    "Cache-Control": "no-cache"
                }
            )
        
        else:
            devices_data = []
            for device_id in device_ids:
                try:
                    spectrum_list = redis_client.get_spectrum_data(device_id, limit=1)
                    anomaly_list = redis_client.get_anomaly_history(device_id, limit=1)
                    device_info = redis_client.get_device(device_id)
                    
                    if spectrum_list:
                        spectrum = downsample_spectrum(spectrum_list[0], max_points)
                        
                        if anomaly_list:
                            spectrum['anomaly_score'] = anomaly_list[0].get('score', 0)
                            spectrum['anomaly_level'] = anomaly_list[0].get('level', 'normal')
                        
                        if device_info:
                            spectrum['device_info'] = {
                                'name': device_info.get('name', device_id),
                                'type': device_info.get('type', 'unknown'),
                                'location': device_info.get('location', '{}'),
                                'status': device_info.get('status', 'online')
                            }
                        
                        devices_data.append(spectrum)
                
                except Exception as e:
                    logger.warning(f"Error processing device {device_id}: {e}")
                    continue
            
            result = {
                "devices": devices_data,
                "total_count": len(device_ids)
            }
            
            compressed, encoding = compress_data(result, accept_encoding or '')
            
            return Response(
                content=compressed,
                media_type="application/msgpack",
                headers={
                    "Content-Encoding": encoding,
                    "X-Original-Size": str(len(msgpack.packb(result))),
                    "X-Device-Count": str(len(device_ids))
                }
            )
    
    except Exception as e:
        logger.error(f"Error in spatial topology API: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/spectrum/spatial-topology/binary")
async def get_spatial_topology_binary(
    max_points: int = Query(200, ge=50, le=1000),
    max_devices: int = Query(10000, ge=100, le=50000),
    accept_encoding: Optional[str] = Header(None)
):
    try:
        device_ids = redis_client.get_all_devices()[:max_devices]
        
        if not device_ids:
            return Response(
                content=msgpack.packb({"devices": [], "total_count": 0}),
                media_type="application/msgpack"
            )
        
        devices_data = []
        for device_id in device_ids:
            try:
                spectrum_list = redis_client.get_spectrum_data(device_id, limit=1)
                anomaly_list = redis_client.get_anomaly_history(device_id, limit=1)
                device_info = redis_client.get_device(device_id)
                
                if spectrum_list:
                    spectrum = downsample_spectrum(spectrum_list[0], max_points)
                    
                    if anomaly_list:
                        spectrum['anomaly_score'] = anomaly_list[0].get('score', 0)
                        spectrum['anomaly_level'] = anomaly_list[0].get('level', 'normal')
                    
                    if device_info:
                        spectrum['device_info'] = {
                            'name': device_info.get('name', device_id),
                            'type': device_info.get('type', 'unknown'),
                            'location': device_info.get('location', '{}'),
                            'status': device_info.get('status', 'online')
                        }
                    
                    devices_data.append(spectrum)
            
            except Exception as e:
                logger.warning(f"Error processing device {device_id}: {e}")
                continue
        
        result = {
            "devices": devices_data,
            "total_count": len(device_ids)
        }
        
        compressed, encoding = compress_data(result, accept_encoding or '')
        
        return Response(
            content=compressed,
            media_type="application/msgpack",
            headers={
                "Content-Encoding": encoding,
                "X-Original-Size": str(len(msgpack.packb(result))),
                "X-Device-Count": str(len(device_ids))
            }
        )
    
    except Exception as e:
        logger.error(f"Error in binary spatial topology API: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/spectrum/batch/{batch_id}")
async def get_spectrum_batch(
    batch_id: int,
    batch_size: int = Query(100, ge=10, le=1000),
    max_points: int = Query(200, ge=50, le=1000)
):
    try:
        device_ids = redis_client.get_all_devices()
        start_idx = batch_id * batch_size
        end_idx = start_idx + batch_size
        
        if start_idx >= len(device_ids):
            return {"devices": [], "has_more": False, "batch_id": batch_id}
        
        batch_devices = device_ids[start_idx:end_idx]
        devices_data = []
        
        for device_id in batch_devices:
            try:
                spectrum_list = redis_client.get_spectrum_data(device_id, limit=1)
                anomaly_list = redis_client.get_anomaly_history(device_id, limit=1)
                device_info = redis_client.get_device(device_id)
                
                if spectrum_list:
                    spectrum = downsample_spectrum(spectrum_list[0], max_points)
                    
                    if anomaly_list:
                        spectrum['anomaly_score'] = anomaly_list[0].get('score', 0)
                        spectrum['anomaly_level'] = anomaly_list[0].get('level', 'normal')
                    
                    if device_info:
                        spectrum['device_info'] = {
                            'name': device_info.get('name', device_id),
                            'type': device_info.get('type', 'unknown'),
                            'location': device_info.get('location', '{}'),
                            'status': device_info.get('status', 'online')
                        }
                    
                    devices_data.append(spectrum)
            
            except Exception as e:
                logger.warning(f"Error processing device {device_id}: {e}")
                continue
        
        result = {
            "devices": devices_data,
            "has_more": end_idx < len(device_ids),
            "batch_id": batch_id,
            "total_batches": (len(device_ids) + batch_size - 1) // batch_size,
            "total_devices": len(device_ids)
        }
        
        return Response(
            content=msgpack.packb(result),
            media_type="application/msgpack"
        )
    
    except Exception as e:
        logger.error(f"Error in batch spectrum API: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.websocket("/ws/topology")
async def websocket_topology_endpoint(websocket: WebSocket):
    await websocket.accept()
    
    try:
        while True:
            data = await websocket.receive_json()
            action = data.get("action", "subscribe")
            
            if action == "subscribe":
                max_points = data.get("max_points", 200)
                max_devices = data.get("max_devices", 10000)
                
                device_ids = redis_client.get_all_devices()[:max_devices]
                
                await websocket.send_json({
                    "type": "metadata",
                    "total_devices": len(device_ids),
                    "max_points": max_points
                })
                
                for i, device_id in enumerate(device_ids):
                    try:
                        spectrum_list = redis_client.get_spectrum_data(device_id, limit=1)
                        anomaly_list = redis_client.get_anomaly_history(device_id, limit=1)
                        device_info = redis_client.get_device(device_id)
                        
                        if spectrum_list:
                            spectrum = downsample_spectrum(spectrum_list[0], max_points)
                            
                            if anomaly_list:
                                spectrum['anomaly_score'] = anomaly_list[0].get('score', 0)
                                spectrum['anomaly_level'] = anomaly_list[0].get('level', 'normal')
                            
                            if device_info:
                                spectrum['device_info'] = {
                                    'name': device_info.get('name', device_id),
                                    'type': device_info.get('type', 'unknown'),
                                    'location': device_info.get('location', '{}'),
                                    'status': device_info.get('status', 'online')
                                }
                            
                            await websocket.send_bytes(msgpack.packb({
                                "type": "device_data",
                                "index": i,
                                "total": len(device_ids),
                                "data": spectrum
                            }))
                    
                    except Exception as e:
                        logger.warning(f"Error streaming device {device_id}: {e}")
                        continue
                
                await websocket.send_json({
                    "type": "complete",
                    "sent_count": len(device_ids)
                })
            
            elif action == "ping":
                await websocket.send_json({"type": "pong", "timestamp": data.get("timestamp")})
    
    except WebSocketDisconnect:
        logger.info("Topology WebSocket client disconnected")
    except Exception as e:
        logger.error(f"WebSocket error: {e}", exc_info=True)


@router.post("/fault/traceback/{device_id}")
async def trigger_fault_traceback(
    device_id: str,
    duration_minutes: int = Query(5, ge=1, le=30, description="分析时长（分钟）")
):
    try:
        device = redis_client.get_device(device_id)
        if not device:
            raise HTTPException(status_code=404, detail=f"Device {device_id} not found")

        import requests
        response = requests.post(
            "http://analytics-engine:8000/fault/traceback",
            json={
                "device_id": device_id,
                "duration_minutes": duration_minutes
            },
            timeout=5
        )
        
        if response.status_code == 200:
            return response.json()
        else:
            redis_client.store_analysis_status(device_id, 'queued', 0, 'Request queued')
            return {
                "status": "queued",
                "message": f"Fault traceback analysis queued for device {device_id}",
                "device_id": device_id
            }
    
    except requests.RequestException:
        redis_client.store_analysis_status(device_id, 'queued', 0, 'Request queued')
        return {
            "status": "queued",
            "message": f"Fault traceback analysis queued for device {device_id}",
            "device_id": device_id
        }
    except Exception as e:
        logger.error(f"Error triggering fault traceback: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/fault/status/{device_id}")
async def get_fault_analysis_status(device_id: str):
    try:
        status = redis_client.get_analysis_status(device_id)
        if not status:
            return {
                "device_id": device_id,
                "status": "not_found",
                "message": "No analysis found for this device"
            }
        return status
    except Exception as e:
        logger.error(f"Error getting analysis status: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/fault/history/{device_id}")
async def get_fault_analysis_history(
    device_id: str,
    limit: int = Query(10, ge=1, le=50)
):
    try:
        history = redis_client.get_fault_analysis_history(device_id, limit)
        return {
            "device_id": device_id,
            "history": history
        }
    except Exception as e:
        logger.error(f"Error getting fault analysis history: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/fault/result/{timestamp}")
async def get_fault_analysis_result(
    device_id: str,
    timestamp: float
):
    try:
        key = f"fault_analysis:{device_id}:{timestamp}"
        data = redis_client.client.get(key)
        if not data:
            raise HTTPException(status_code=404, detail="Analysis result not found")
        
        import json
        return json.loads(data)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting fault analysis result: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/fault/notify")
async def receive_fault_notification(
    notification: Dict[str, Any]
):
    try:
        device_id = notification.get('device_id')
        result = notification.get('result')
        
        if device_id and result:
            redis_client.store_fault_analysis(device_id, result)
            
            from ..mqtt_client import active_connections
            for connection in active_connections:
                await connection.send_json({
                    "type": "fault_analysis_complete",
                    "device_id": device_id,
                    "result": result
                })
        
        return {"status": "success"}
    except Exception as e:
        logger.error(f"Error processing fault notification: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))
