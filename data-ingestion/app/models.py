from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime


class VibrationData(BaseModel):
    device_id: str = Field(..., description="设备唯一标识")
    sensor_id: str = Field(..., description="传感器标识")
    timestamp: float = Field(..., description="时间戳 (Unix 时间)")
    x: List[float] = Field(..., description="X轴振动加速度数据")
    y: List[float] = Field(..., description="Y轴振动加速度数据")
    z: List[float] = Field(..., description="Z轴振动加速度数据")
    sampling_rate: int = Field(default=1000, description="采样率 (Hz)")


class DeviceInfo(BaseModel):
    device_id: str
    name: str
    type: str
    location: str
    status: str = "online"
    last_update: Optional[datetime] = None


class AnomalyScore(BaseModel):
    device_id: str
    score: float
    timestamp: float
    level: str  # normal, warning, critical


class SpectrumData(BaseModel):
    device_id: str
    frequencies: List[float]
    magnitudes: List[float]
    timestamp: float
