import time
import logging
import numpy as np
import json
import threading
from typing import Dict, Any

from .redis_client import redis_client
from .spectrum_analyzer import SpectrumAnalyzer
from .anomaly_detector import AnomalyDetector
from .fault_traceback_service import fault_traceback_service

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AnalyticsService:
    def __init__(self):
        self.spectrum_analyzer = SpectrumAnalyzer()
        self.anomaly_detector = AnomalyDetector(
            n_estimators=100,
            contamination=0.05
        )
        self.device_locations: Dict[str, Dict[str, float]] = {}
        self.processing_interval = 1.0
        self.running = False

    def load_device_locations(self):
        devices = redis_client.get_all_devices()
        for device_id in devices:
            device_info = redis_client.get_device_info(device_id)
            if device_info and 'location' in device_info:
                try:
                    loc = json.loads(device_info['location'])
                    if isinstance(loc, dict) and 'x' in loc and 'y' in loc:
                        self.device_locations[device_id] = {
                            'x': float(loc['x']),
                            'y': float(loc['y'])
                        }
                except:
                    self.device_locations[device_id] = {'x': 0.0, 'y': 0.0}
        logger.info(f"Loaded locations for {len(self.device_locations)} devices")

    def process_device_data(self, device_id: str) -> bool:
        vibration_data = redis_client.get_latest_vibration(device_id)
        if not vibration_data:
            return False

        try:
            x = np.array(vibration_data['x'], dtype=np.float64)
            y = np.array(vibration_data['y'], dtype=np.float64)
            z = np.array(vibration_data['z'], dtype=np.float64)
            sampling_rate = vibration_data.get('sampling_rate', 1000)
            timestamp = vibration_data['timestamp']

            spectrum_result = self.spectrum_analyzer.compute_3axis_spectrum(
                x, y, z, x, sampling_rate
            )
            spectrum_result['device_id'] = device_id
            spectrum_result['timestamp'] = timestamp

            redis_client.store_spectrum_data(device_id, spectrum_result)

            features = self.spectrum_analyzer.extract_features(
                np.array(spectrum_result['combined_magnitude']),
                np.array(spectrum_result['frequencies'])
            )

            self.anomaly_detector.add_sample(device_id, features)

            anomaly_result = self.anomaly_detector.compute_anomaly_score(
                device_id, features, self.device_locations
            )

            if anomaly_result.get('model_trained', False):
                anomaly_history = redis_client.get_historical_spectrum(device_id, limit=20)
                if len(anomaly_history) > 0:
                    spatiotemporal_result = self.anomaly_detector.compute_spatiotemporal_score(
                        device_id,
                        [{'score': anomaly_result['score']}],
                        self.device_locations
                    )
                    anomaly_result.update(spatiotemporal_result)

                anomaly_data = {
                    'device_id': device_id,
                    'timestamp': timestamp,
                    'score': anomaly_result['score'],
                    'level': anomaly_result['level'],
                    'features': features,
                    'raw_score': anomaly_result.get('raw_score', 0)
                }
                redis_client.store_anomaly_score(device_id, anomaly_data)

                if anomaly_result['level'] in ['warning', 'critical']:
                    logger.warning(
                        f"Anomaly detected for device {device_id}: "
                        f"score={anomaly_result['score']:.4f}, level={anomaly_result['level']}"
                    )

            return True

        except Exception as e:
            logger.error(f"Error processing device {device_id}: {e}", exc_info=True)
            return False

    def run(self):
        self.running = True
        logger.info("Starting analytics engine service...")
        
        fault_traceback_service.start()
        
        from .api_server import start_api_server
        import threading
        api_thread = threading.Thread(target=start_api_server, daemon=True)
        api_thread.start()
        logger.info("API server started on port 8000")

        while self.running:
            try:
                self.load_device_locations()
                device_ids = redis_client.get_all_devices()

                for device_id in device_ids:
                    self.process_device_data(device_id)

                time.sleep(self.processing_interval)

            except KeyboardInterrupt:
                logger.info("Received shutdown signal")
                break
            except Exception as e:
                logger.error(f"Error in main loop: {e}", exc_info=True)
                time.sleep(5.0)
        
        fault_traceback_service.stop()
        logger.info("Analytics engine service stopped")


def main():
    service = AnalyticsService()
    service.run()


if __name__ == "__main__":
    main()
