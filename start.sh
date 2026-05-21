#!/bin/bash

echo "========================================"
echo "大型旋转机械健康监测系统 - 启动脚本"
echo "========================================"

echo ""
echo "[1/3] 创建必要的目录..."
mkdir -p mqtt/data mqtt/log

echo ""
echo "[2/3] 启动 Docker 服务..."
docker-compose up -d --build

echo ""
echo "[3/3] 等待服务启动..."
sleep 10

echo ""
echo "========================================"
echo "服务启动完成！"
echo "========================================"
echo ""
echo "API 文档:    http://localhost:8000/docs"
echo "可视化大屏:  http://localhost:5173"
echo "MQTT Broker: localhost:1883"
echo "Redis:       localhost:6379"
echo ""
echo "查看服务状态: docker-compose ps"
echo "查看服务日志: docker-compose logs -f"
echo "停止服务:    ./stop.sh"
echo ""
