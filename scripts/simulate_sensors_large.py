import paho.mqtt.client as mqtt
import json
import time
import random
import numpy as np
from datetime import datetime
import argparse

BROKER = "localhost"
PORT = 1883
TOPIC = "sensors/vibration"

def generate_devices(count):
    devices = []
    types = ['风机', '轴承', '齿轮箱', '发电机', '压缩机']
    
    for i in range(count):
        device_type = random.choice(types)
        prefix = device_type[0].upper()
        devices.append({
            "device_id": f"{prefix}-{str(i+1).zfill(5)}",
            "name": f"{device_type}{i+1}号",
            "type": device_type,
            "location": json.dumps({
                "x": random.uniform(0, 100),
                "y": random.uniform(0, 100),
                "z": random.uniform(0, 50)
            })
        })
    
    return devices

def generate_vibration_data(device_id, base_freq=50, anomaly=False):
    sampling_rate = 1000
    duration = 0.5
    n_samples = int(sampling_rate * duration)
    t = np.linspace(0, duration, n_samples, endpoint=False)

    base_amplitude = 1.0
    noise_level = 0.1

    if anomaly:
        base_amplitude = random.uniform(2.0, 4.0)
        noise_level = 0.3
        base_freq = random.choice([30, 60, 90, 120, 150])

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
    parser = argparse.ArgumentParser(description='模拟传感器数据生成器')
    parser.add_argument('--devices', type=int, default=10000, help='设备数量')
    parser.add_argument('--rate', type=float, default=1.0, help='发送频率（秒）')
    parser.add_argument('--anomaly-rate', type=float, default=0.1, help='异常数据比例')
    args = parser.parse_args()

    client = mqtt.Client()
    client.on_connect = on_connect
    client.connect(BROKER, PORT, 60)
    client.loop_start()

    print(f"生成 {args.devices} 个设备...")
    devices = generate_devices(args.devices)

    import requests
    batch_size = 1000
    for i in range(0, len(devices), batch_size):
        batch = devices[i:i+batch_size]
        for device in batch:
            try:
                requests.post(
                    "http://localhost:8000/api/v1/devices",
                    json=device,
                    timeout=5
                )
            except Exception as e:
                print(f"Failed to register device {device['device_id']}: {e}")
        print(f"已注册 {min(i+batch_size, len(devices))} / {len(devices)} 个设备")
        time.sleep(0.5)

    print(f"\n开始发送模拟传感器数据... (Ctrl+C 停止)")
    print(f"设备数量: {len(devices)}")
    print(f"采样率: 1000 Hz")
    print(f"发送频率: {args.rate} 秒/次")
    print(f"异常比例: {args.anomaly_rate * 100}%")
    print()

    message_count = 0
    start_time = time.time()
    
    try:
        while True:
            batch_start = time.time()
            
            for device in devices:
                anomaly = random.random() < args.anomaly_rate
                data = generate_vibration_data(device["device_id"], anomaly=anomaly)
                client.publish(
                    f"{TOPIC}/{device['device_id']}",
                    json.dumps(data),
                    qos=0
                )
                message_count += 1

                if message_count % 1000 == 0:
                    elapsed = time.time() - start_time
                    rate = message_count / elapsed
                    status = "ANOMALY" if anomaly else "normal"
                    print(f"[{datetime.now().strftime('%H:%M:%S')}] "
                          f"已发送 {message_count} 条消息 | "
                          f"速率: {rate:.1f} 条/秒 | "
                          f"最新: {device['device_id']} | "
                          f"状态: {status}")

            batch_elapsed = time.time() - batch_start
            sleep_time = max(0, args.rate - batch_elapsed)
            if sleep_time > 0:
                time.sleep(sleep_time)

    except KeyboardInterrupt:
        elapsed = time.time() - start_time
        print(f"\n停止发送数据")
        print(f"总发送量: {message_count} 条")
        print(f"总时长: {elapsed:.1f} 秒")
        print(f"平均速率: {message_count/elapsed:.1f} 条/秒")
        client.loop_stop()
        client.disconnect()

if __name__ == "__main__":
    main()
