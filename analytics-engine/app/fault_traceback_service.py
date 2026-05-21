import time
import logging
import json
import threading
from typing import Dict, Any, Optional
import requests
from datetime import datetime

from .redis_client import redis_client
from .fault_traceback import FaultTracebackAnalyzer

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DATA_INGESTION_URL = "http://data-ingestion:8000"


class FaultTracebackService:
    def __init__(self):
        self.analyzer = FaultTracebackAnalyzer()
        self.analysis_queue = []
        self.running = False
        self.worker_thread = None

    def start(self):
        self.running = True
        self.worker_thread = threading.Thread(target=self._worker_loop, daemon=True)
        self.worker_thread.start()
        logger.info("Fault traceback service started")

    def stop(self):
        self.running = False
        if self.worker_thread:
            self.worker_thread.join(timeout=5)
        logger.info("Fault traceback service stopped")

    def request_analysis(self, device_id: str, duration_minutes: int = 5) -> Dict[str, Any]:
        existing_status = redis_client.get_analysis_status(device_id)
        if existing_status and existing_status.get('status') == 'processing':
            return {
                'status': 'already_processing',
                'message': f'Analysis already in progress for device {device_id}',
                'progress': existing_status.get('progress', 0)
            }

        redis_client.store_analysis_status(device_id, 'queued', 0, 'Analysis queued')
        
        self.analysis_queue.append({
            'device_id': device_id,
            'duration_minutes': duration_minutes,
            'request_time': time.time()
        })

        logger.info(f"Analysis request queued for device {device_id}")
        return {
            'status': 'queued',
            'message': f'Analysis request accepted for device {device_id}',
            'queue_position': len(self.analysis_queue)
        }

    def _worker_loop(self):
        while self.running:
            try:
                if self.analysis_queue:
                    request = self.analysis_queue.pop(0)
                    self._process_request(request)
                else:
                    time.sleep(0.5)
            except Exception as e:
                logger.error(f"Error in worker loop: {e}", exc_info=True)
                time.sleep(1)

    def _process_request(self, request: Dict[str, Any]):
        device_id = request['device_id']
        duration_minutes = request.get('duration_minutes', 5)

        try:
            logger.info(f"Processing fault traceback for device {device_id}")
            redis_client.store_analysis_status(device_id, 'processing', 10, 'Collecting historical data')

            end_time = time.time()
            start_time = end_time - duration_minutes * 60

            vibration_history = redis_client.get_vibration_time_range(
                device_id, start_time, end_time
            )

            if len(vibration_history) == 0:
                redis_client.store_analysis_status(
                    device_id, 'failed', 0, 
                    f'No historical data available for the last {duration_minutes} minutes'
                )
                return

            redis_client.store_analysis_status(device_id, 'processing', 30, 'Analyzing vibration data')

            device_info = redis_client.get_device(device_id)

            analysis_result = self.analyzer.analyze_fault_traceback(
                device_id,
                vibration_history,
                device_info,
                duration_minutes
            )

            if 'error' in analysis_result:
                redis_client.store_analysis_status(
                    device_id, 'failed', 0, analysis_result['error']
                )
                return

            redis_client.store_analysis_status(device_id, 'processing', 80, 'Saving results')

            redis_client.store_fault_analysis(device_id, analysis_result)

            redis_client.store_analysis_status(device_id, 'completed', 100, 'Analysis complete')

            self._notify_frontend(device_id, analysis_result)

            logger.info(f"Fault traceback analysis completed for device {device_id}")

        except Exception as e:
            logger.error(f"Error processing request for {device_id}: {e}", exc_info=True)
            redis_client.store_analysis_status(
                device_id, 'failed', 0, f'Internal error: {str(e)}'
            )

    def _notify_frontend(self, device_id: str, result: Dict[str, Any]):
        try:
            import requests
            requests.post(
                f"{DATA_INGESTION_URL}/api/v1/fault/notify",
                json={
                    'device_id': device_id,
                    'result': result
                },
                timeout=5
            )
        except Exception as e:
            logger.warning(f"Failed to notify frontend: {e}")

    def get_analysis_status(self, device_id: str) -> Optional[Dict[str, Any]]:
        return redis_client.get_analysis_status(device_id)

    def get_analysis_history(self, device_id: str, limit: int = 10) -> list:
        return redis_client.get_fault_analysis_history(device_id, limit)


fault_traceback_service = FaultTracebackService()
