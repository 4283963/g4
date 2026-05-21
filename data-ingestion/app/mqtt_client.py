import os
import json
import asyncio
import logging
from typing import Callable
import paho.mqtt.client as mqtt
from .redis_client import redis_client

logger = logging.getLogger(__name__)


class MQTTClient:
    def __init__(self):
        self.broker = os.getenv("MQTT_BROKER", "localhost")
        self.port = int(os.getenv("MQTT_PORT", "1883"))
        self.topic = "sensors/vibration/#"
        self.client = mqtt.Client(client_id="data-ingestion-service")
        self._connected = False
        self._callbacks = []

    def add_data_callback(self, callback: Callable):
        self._callbacks.append(callback)

    def on_connect(self, client, userdata, flags, rc):
        if rc == 0:
            logger.info(f"Connected to MQTT broker at {self.broker}:{self.port}")
            client.subscribe(self.topic)
            self._connected = True
        else:
            logger.error(f"Failed to connect to MQTT broker, code: {rc}")

    def on_message(self, client, userdata, msg):
        try:
            data = json.loads(msg.payload.decode())
            logger.debug(f"Received vibration data from {data.get('device_id', 'unknown')}")

            redis_client.store_vibration_data(data['device_id'], data)
            redis_client.update_device_status(data['device_id'], "online")

            for callback in self._callbacks:
                asyncio.run_coroutine_threadsafe(callback(data), asyncio.get_event_loop())

        except Exception as e:
            logger.error(f"Error processing MQTT message: {e}")

    def on_disconnect(self, client, userdata, rc):
        logger.warning(f"Disconnected from MQTT broker, code: {rc}")
        self._connected = False

    def connect(self):
        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message
        self.client.on_disconnect = self.on_disconnect

        try:
            self.client.connect(self.broker, self.port, keepalive=60)
            self.client.loop_start()
        except Exception as e:
            logger.error(f"Error connecting to MQTT broker: {e}")

    def disconnect(self):
        self.client.loop_stop()
        self.client.disconnect()

    def publish(self, topic: str, payload: dict):
        if self._connected:
            self.client.publish(topic, json.dumps(payload))


mqtt_client = MQTTClient()
