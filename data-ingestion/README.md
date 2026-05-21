# Data Ingestion Module

## 功能说明
- 通过 MQTT 协议高频采集传感器上传的原始三轴振动加速度时序数据
- 提供 REST API 接口供其他模块调用
- WebSocket 实时推送数据到前端
- Redis 作为数据缓存层

## API 接口

### 数据采集
- `POST /api/v1/data` - 接收振动数据
- `GET /api/v1/data/{device_id}` - 获取设备振动数据

### 设备管理
- `POST /api/v1/devices` - 注册设备
- `GET /api/v1/devices` - 获取所有设备列表
- `GET /api/v1/devices/{device_id}` - 获取单个设备信息

### 异常评分
- `POST /api/v1/anomaly` - 存储异常评分
- `GET /api/v1/anomaly/{device_id}` - 获取异常历史

### 频谱数据
- `POST /api/v1/spectrum` - 存储频谱数据
- `GET /api/v1/spectrum/{device_id}` - 获取频谱数据

### WebSocket
- `WS /api/v1/ws` - 实时数据推送
