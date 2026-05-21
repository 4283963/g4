# 大型旋转机械健康监测系统

## 系统架构

### 1. data-ingestion (Python/FastAPI)
- 通过 MQTT 协议高频采集传感器上传的原始三轴振动加速度时序数据
- 提供 REST API 接口供其他模块调用
- 使用 Redis 作为数据缓存层

### 2. analytics-engine (Python/C++ Extension)
- 利用 NumPy 和 C++ 绑定的 FFT 将时序信号转为频谱数据
- 利用 Isolation Forest 算法计算时空拓扑下的设备异常度评分
- 高性能 C++ 扩展处理大规模 FFT 计算

### 3. dashboard-client (Vue3 + ECharts)
- Canvas/WebGL 层次化大屏
- 动态绘制数万个设备节点的高维频域瀑布图
- 热力时空拓扑图展示

## 快速启动

```bash
docker-compose up -d
```

访问地址：
- API 文档: http://localhost:8000/docs
- 可视化大屏: http://localhost:5173
