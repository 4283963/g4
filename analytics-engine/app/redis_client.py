import os
import redis
import json
import logging
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
import numpy as np

logger = logging.getLogger(__name__)


class RedisClient:
    def __init__(self):
        self.host = os.getenv("REDIS_HOST", "localhost")
        self.port = int(os.getenv("REDIS_PORT", "6379"))
        self.client = redis.Redis(
            host=self.host,
            port=self.port,
            decode_responses=True
        )

    def store_vibration_data(self, device_id: str, data: Dict[str, Any]):
        key = f"vibration:{device_id}:{data['timestamp']}"
        self.client.setex(key, 3600, json.dumps(data))
        self.client.lpush(f"vibration:list:{device_id}", key)
        self.client.ltrim(f"vibration:list:{device_id}", 0, 1000)
        
        raw_key = f"raw_vibration:{device_id}:{data['timestamp']}"
        self.client.setex(raw_key, 1800, json.dumps(data))
        self.client.lpush(f"raw_vibration:list:{device_id}", raw_key)
        self.client.ltrim(f"raw_vibration:list:{device_id}", 0, 600)

    def get_latest_vibration(self, device_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        keys = self.client.lrange(f"vibration:list:{device_id}", 0, limit - 1)
        result = []
        for key in keys:
            data = self.client.get(key)
            if data:
                result.append(json.loads(data))
        return result

    def get_vibration_time_range(self, device_id: str, start_time: float, end_time: float) -> List[Dict[str, Any]]:
        keys = self.client.lrange(f"raw_vibration:list:{device_id}", 0, -1)
        result = []
        for key in keys:
            try:
                timestamp = float(key.split(':')[-1])
                if start_time <= timestamp <= end_time:
                    data = self.client.get(key)
                    if data:
                        result.append(json.loads(data))
            except (ValueError, IndexError):
                continue
        result.sort(key=lambda x: x['timestamp'])
        return result

    def store_anomaly_score(self, device_id: str, score_data: Dict[str, Any]):
        key = f"anomaly:{device_id}:{score_data['timestamp']}"
        self.client.setex(key, 86400, json.dumps(score_data))
        self.client.lpush(f"anomaly:list:{device_id}", key)
        self.client.ltrim(f"anomaly:list:{device_id}", 0, 100)

    def get_anomaly_history(self, device_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        keys = self.client.lrange(f"anomaly:list:{device_id}", 0, limit - 1)
        result = []
        for key in keys:
            data = self.client.get(key)
            if data:
                result.append(json.loads(data))
        return result

    def store_spectrum_data(self, device_id: str, spectrum_data: Dict[str, Any]):
        key = f"spectrum:{device_id}:{spectrum_data['timestamp']}"
        self.client.setex(key, 3600, json.dumps(spectrum_data))
        self.client.lpush(f"spectrum:list:{device_id}", key)
        self.client.ltrim(f"spectrum:list:{device_id}", 0, 100)

    def get_spectrum_data(self, device_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        keys = self.client.lrange(f"spectrum:list:{device_id}", 0, limit - 1)
        result = []
        for key in keys:
            data = self.client.get(key)
            if data:
                result.append(json.loads(data))
        return result

    def store_fault_analysis(self, device_id: str, analysis_data: Dict[str, Any]):
        key = f"fault_analysis:{device_id}:{analysis_data['timestamp']}"
        self.client.setex(key, 86400 * 7, json.dumps(analysis_data))
        self.client.lpush(f"fault_analysis:list:{device_id}", key)
        self.client.ltrim(f"fault_analysis:list:{device_id}", 0, 20)

    def get_fault_analysis_history(self, device_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        keys = self.client.lrange(f"fault_analysis:list:{device_id}", 0, limit - 1)
        result = []
        for key in keys:
            data = self.client.get(key)
            if data:
                result.append(json.loads(data))
        return result

    def store_analysis_status(self, device_id: str, status: str, progress: float = 0, message: str = ""):
        key = f"analysis_status:{device_id}"
        status_data = {
            "device_id": device_id,
            "status": status,
            "progress": progress,
            "message": message,
            "timestamp": datetime.now().timestamp()
        }
        self.client.setex(key, 3600, json.dumps(status_data))

    def get_analysis_status(self, device_id: str) -> Optional[Dict[str, Any]]:
        key = f"analysis_status:{device_id}"
        data = self.client.get(key)
        return json.loads(data) if data else None

    def register_device(self, device_info: Dict[str, Any]):
        key = f"device:{device_info['device_id']}"
        device_info['last_update'] = datetime.now().isoformat()
        self.client.hset(key, mapping=device_info)
        self.client.sadd("devices:all", device_info['device_id'])

    def get_device(self, device_id: str) -> Optional[Dict[str, Any]]:
        key = f"device:{device_id}"
        data = self.client.hgetall(key)
        return data if data else None

    def get_all_devices(self) -> List[str]:
        return list(self.client.smembers("devices:all"))

    def update_device_status(self, device_id: str, status: str):
        key = f"device:{device_id}"
        self.client.hset(key, "status", status)
        self.client.hset(key, "last_update", datetime.now().isoformat())


redis_client = RedisClient()
