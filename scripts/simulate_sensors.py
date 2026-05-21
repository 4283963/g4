import paho.mqtt.client as mqtt
import json
import time
import random
import numpy as np
from datetime import datetime

BROKER = "localhost"
PORT = 1883
TOPIC = "sensors/vibration"

DEVICES = [
    {"device_id": "WTG-001", "name": "风力发电机A1", "type": "风机", "location": '{"x": 10, "y": 20}'},
    {"device_id": "WTG-002", "name": "风力发电机A2", "type": "风机", "location": '{"x": 30, "y": 20}'},
    {"device_id": "WTG-003", "name": "风力发电机A3", "type": "风机", "location": '{"x": 50, "y": 20}'},
    {"device_id": "WTG-004", "name": "风力发电机B1", "type": "风机", "location": '{"x": 10, "y": 50}'},
    {"device_id": "WTG-005", "name": "风力发电机B2", "type": "风机", "location": '{"x": 30, "y": 50}'},
    {"device_id": "WTG-006", "name": "风力发电机B3", "type": "风机", "location": '{"x": 50, "y": 50}'},
    {"device_id": "BRG-001", "name": "主轴承C1", "type": "轴承", "location": '{"x": 70, "y": 35}'},
    {"device_id": "BRG-002", "name": "主轴承C2", "type": "轴承", "location": '{"x": 90, "y": 35}'},
]

def generate_vibration_data(device_id, base_freq=50, anomaly=False):
    sampling_rate = 1000
    duration = 1.0
    n_samples = int(sampling_rate * duration)
    t = np.linspace(0, duration, n_samples, endpoint=False)

    base_amplitude = 1.0
    noise_level = 0.1

    if anomaly:
        base_amplitude = random.uniform(2.0, 4.0)
        noise_level = 0.3
        base_freq = random.choice([30, 60, 90, 120])

    x = (base_amplitude * np.sin(2 * np.pi * base_freq * t) +
         0.5 * np.sin(2 * np.pi * 2 * base_freq * t) +
         0.3 * np.sin(2 * np.pi * 3 * base_freq * t) +
         noise_level * np.random.randn(n_samples))

    y = (base_amplitude * 0.8 * np.sin(2 * np.pi * base_freq * t + np.pi/4) +
         0.4 * np.sin(2 * np.pi * 2 * base_freq * t) +
         noise_level * np.random.randn(n_samples))

    z = (base_amplitude * 0.6 * np.sin(2 * np.pi * base_freq * t + np.pi/2) +
         0.2 * np.sin(2 * np.pi * 2 * base_freq * t) +
         noise_level * np.random.randn(n_samples))

    return {
        "device_id": device_id,
        "sensor_id": f"{device_id}-ACC",
        "timestamp": time.time(),
        "x": x.tolist(),
        "y": y.tolist(),
        "z": z.tolist(),
        "sampling_rate": sampling_rate
    }

def on_connect(client, userdata, flags, rc):
    print(f"Connected to MQTT broker with code {rc}")

def main():
    client = mqtt.Client()
    client.on_connect = on_connect
    client.connect(BROKER, PORT, 60)
    client.loop_start()

    import requests
    for device in DEVICES:
        try:
            response = requests.post(
                "http://localhost:8000/api/v1/devices",
                json=device
            )
            print(f"Registered device {device['device_id']}: {response.status_code}")
        except Exception as e:
            print(f"Failed to register device {device['device_id']}: {e}")

    print("\n开始发送模拟传感器数据... (Ctrl+C 停止)")
    print("设备数量:", len(DEVICES))
    print("采样率: 1000 Hz")
    print()

    message_count = 0
    try:
        while True:
            for device in DEVICES:
                anomaly = random.random() < 0.1
                data = generate_vibration_data(device["device_id"], anomaly=anomaly)
                client.publish(f"{TOPIC}/{device['device_id']}", json.dumps(data))
                message_count += 1

                if message_count % 50 == 0:
                    status = "ANOMALY" if anomaly else "normal"
                    print(f"[{datetime.now().strftime('%H:%M:%S')}] "
                          f"已发送 {message_count} 条消息 | "
                          f"最新: {device['device_id']} | "
                          f"状态: {status}")

            time.sleep(1)

    except KeyboardInterrupt:
        print("\n停止发送数据")
        client.loop_stop()
        client.disconnect()

if __name__ == "__main__":
    main()
