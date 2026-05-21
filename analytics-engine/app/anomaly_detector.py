import numpy as np
from sklearn.ensemble import IsolationForest
from typing import List, Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)


class AnomalyDetector:
    def __init__(self, n_estimators: int = 100, contamination: float = 0.1):
        self.models: Dict[str, IsolationForest] = {}
        self.feature_buffers: Dict[str, List[Dict[str, float]]] = {}
        self.n_estimators = n_estimators
        self.contamination = contamination
        self.min_samples = 50
        self.spatial_weights = {}

    def _extract_feature_vector(self, features: Dict[str, float]) -> np.ndarray:
        feature_order = [
            'peak_frequency', 'peak_magnitude', 'rms', 'mean',
            'std', 'skewness', 'kurtosis', 'crest_factor'
        ]
        return np.array([features.get(f, 0.0) for f in feature_order]).reshape(1, -1)

    def _build_spatial_features(self, device_id: str, features: Dict[str, float], 
                                  device_locations: Dict[str, Dict[str, float]]) -> np.ndarray:
        base_vector = self._extract_feature_vector(features)
        
        spatial_features = np.zeros((1, len(base_vector[0]) + 2))
        
        spatial_features[0, :-2] = base_vector[0]
        
        device_info = device_locations.get(device_id, {})
        spatial_features[0, -2] = float(device_info.get('x', 0))
        spatial_features[0, -1] = float(device_info.get('y', 0))
        
        return spatial_features

    def add_sample(self, device_id: str, features: Dict[str, float]):
        if device_id not in self.feature_buffers:
            self.feature_buffers[device_id] = []
        
        self.feature_buffers[device_id].append(features)
        
        if len(self.feature_buffers[device_id]) > 500:
            self.feature_buffers[device_id] = self.feature_buffers[device_id][-500:]

    def train_model(self, device_id: str, device_locations: Optional[Dict[str, Dict[str, float]]] = None):
        buffer = self.feature_buffers.get(device_id, [])
        if len(buffer) < self.min_samples:
            return False

        feature_matrix = []
        for features in buffer:
            if device_locations and device_id in device_locations:
                vec = self._build_spatial_features(device_id, features, device_locations)
            else:
                vec = self._extract_feature_vector(features)
            feature_matrix.append(vec[0])

        feature_matrix = np.array(feature_matrix)

        model = IsolationForest(
            n_estimators=self.n_estimators,
            contamination=self.contamination,
            random_state=42
        )
        model.fit(feature_matrix)
        self.models[device_id] = model

        logger.info(f"Trained Isolation Forest model for device {device_id} with {len(buffer)} samples")
        return True

    def compute_anomaly_score(self, device_id: str, features: Dict[str, float],
                             device_locations: Optional[Dict[str, Dict[str, float]]] = None) -> Dict[str, Any]:
        if device_id not in self.models:
            if not self.train_model(device_id, device_locations):
                return {
                    'score': 0.0,
                    'level': 'normal',
                    'model_trained': False
                }

        model = self.models[device_id]
        
        if device_locations and device_id in device_locations:
            feature_vector = self._build_spatial_features(device_id, features, device_locations)
        else:
            feature_vector = self._extract_feature_vector(features)

        raw_score = model.decision_function(feature_vector)[0]
        
        normalized_score = (1 - raw_score) / 2

        level = 'normal'
        if normalized_score > 0.7:
            level = 'critical'
        elif normalized_score > 0.4:
            level = 'warning'

        return {
            'score': float(normalized_score),
            'level': level,
            'model_trained': True,
            'raw_score': float(raw_score)
        }

    def compute_spatiotemporal_score(self, device_id: str, scores: List[Dict[str, Any]],
                                   device_locations: Dict[str, Dict[str, float]]) -> Dict[str, Any]:
        if len(scores) < 2:
            return scores[-1] if scores else {'score': 0.0, 'level': 'normal'}

        base_score = scores[-1]['score']
        
        recent_scores = [s['score'] for s in scores[-10:]]
        trend = np.polyfit(range(len(recent_scores)), recent_scores, 1)[0] if len(recent_scores) >= 2 else 0
        
        device_info = device_locations.get(device_id, {})
        x, y = device_info.get('x', 0), device_info.get('y', 0)
        
        spatial_factor = 1.0
        for other_id, other_info in device_locations.items():
            if other_id != device_id and other_id in self.models:
                dx = x - other_info.get('x', 0)
                dy = y - other_info.get('y', 0)
                distance = np.sqrt(dx**2 + dy**2)
                if distance < 10.0 and other_id in self.feature_buffers:
                    other_scores = [s.get('score', 0) for s in scores[-5:]]
                    spatial_factor += np.mean(other_scores) * 0.1

        final_score = min(1.0, base_score * spatial_factor + trend * 0.5)
        
        level = 'normal'
        if final_score > 0.7:
            level = 'critical'
        elif final_score > 0.4:
            level = 'warning'

        return {
            'score': float(final_score),
            'level': level,
            'trend': float(trend),
            'spatial_factor': float(spatial_factor)
        }
