import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from shared.kafka_client import KafkaClient

from src.api.routes import router as inventory_router, set_kafka_client
from src.application.event_consumer import create_event_consumer
from src.config import settings
from src.infrastructure.database import init_db

# Configurar logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# Variables globales para el manejo de Kafka
kafka_client = None
background_task = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manejo del ciclo de vida de la aplicación"""
    global kafka_client, background_task

    # Inicializar base de datos
    logger.info("Inicializando base de datos...")
    await init_db()

    # Inicializar cliente Kafka
    logger.info("Inicializando cliente Kafka...")
    kafka_client = KafkaClient(settings, settings.SERVICE_NAME)

    # Establecer cliente Kafka en las rutas
    set_kafka_client(kafka_client)

    # Crear y configurar consumidor de eventos
    logger.info("Configurando consumidor de eventos...")
    event_consumer = await create_event_consumer(kafka_client)

    # Iniciar tarea en background para consumir eventos
    background_task = asyncio.create_task(event_consumer.start_consuming())

    logger.info("Aplicación iniciada correctamente")
    yield

    # Limpiar recursos
    logger.info("Cerrando aplicación...")
    if background_task:
        background_task.cancel()
        try:
            await background_task
        except asyncio.CancelledError:
            pass

    if kafka_client:
        kafka_client.close()

    logger.info("Aplicación cerrada")


# Crear aplicación FastAPI
app = FastAPI(
    title="Inventory Service",
    description="Microservicio de gestión de inventario con DDD y Kafka",
    version="1.0.0",
    lifespan=lifespan,
)

# Configurar CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Incluir rutas
app.include_router(inventory_router)


@app.get("/")
async def root():
    """Endpoint raíz"""
    return {"service": "Inventory Service", "version": "1.0.0", "status": "running"}


@app.get("/health")
async def health_check():
    """Endpoint de health check"""
    return {
        "status": "healthy",
        "service": "inventory-service",
        "kafka_connected": kafka_client is not None,
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("src.main:app", host="0.0.0.0", port=settings.SERVICE_PORT, reload=True)
