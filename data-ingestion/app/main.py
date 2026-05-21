from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
import logging
from contextlib import asynccontextmanager

from .api.routes import router as api_router
from .api.routes_v3 import router as api_router_v3
from .mqtt_client import mqtt_client

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting data ingestion service...")
    mqtt_client.connect()
    yield
    logger.info("Shutting down data ingestion service...")
    mqtt_client.disconnect()


app = FastAPI(
    title="Industrial Health Monitoring - Data Ingestion API",
    description="High-frequency vibration data ingestion service for rotating machinery",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(GZipMiddleware, minimum_size=1000)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Content-Encoding", "X-Original-Size", "X-Device-Count", "X-Stream-Enabled"]
)

app.include_router(api_router)
app.include_router(api_router_v3)


@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "data-ingestion"}


@app.get("/")
async def root():
    return {
        "message": "Industrial Health Monitoring System - Data Ingestion Service",
        "docs": "/docs",
        "health": "/health",
        "api_versions": {
            "v1": "/api/v1",
            "v3": "/api/v3"
        }
    }
