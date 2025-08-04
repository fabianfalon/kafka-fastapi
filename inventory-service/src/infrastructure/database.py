import logging
from collections.abc import AsyncGenerator

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo import ASCENDING

from src.config import settings

logger = logging.getLogger(__name__)

# Cliente de MongoDB
client: AsyncIOMotorClient = None
database: AsyncIOMotorDatabase = None


async def init_db():
    """Inicializa la conexión a la base de datos"""
    global client, database

    try:
        # Conectar a MongoDB
        client = AsyncIOMotorClient(settings.MONGODB_URL)
        database = client[settings.MONGODB_DATABASE]

        # Verificar conexión
        await client.admin.command("ping")
        logger.info("Conexión a MongoDB establecida correctamente")

        # Crear índices
        await create_indexes()

    except Exception as e:
        logger.error(f"Error conectando a MongoDB: {e}")
        raise


async def create_indexes():
    """Crea los índices necesarios para la base de datos"""
    try:
        # Índices para productos
        await database.products.create_index([("sku", ASCENDING)], unique=True)
        await database.products.create_index([("status", ASCENDING)])
        await database.products.create_index([("available_quantity", ASCENDING)])

        # Índices para reservas
        await database.stock_reservations.create_index([("order_id", ASCENDING)])
        await database.stock_reservations.create_index([("product_id", ASCENDING)])
        await database.stock_reservations.create_index([("status", ASCENDING)])
        await database.stock_reservations.create_index([("expires_at", ASCENDING)])

        logger.info("Índices creados correctamente")

    except Exception as e:
        logger.error(f"Error creando índices: {e}")
        raise


async def get_db() -> AsyncGenerator[AsyncIOMotorDatabase, None]:
    """Obtiene la instancia de la base de datos"""
    if database is None:
        raise Exception("Base de datos no inicializada")
    yield database


async def close_db():
    """Cierra la conexión a la base de datos"""
    global client
    if client:
        client.close()
        logger.info("Conexión a MongoDB cerrada")


# Colecciones de la base de datos
def get_products_collection():
    """Obtiene la colección de productos"""
    return database.products


def get_stock_reservations_collection():
    """Obtiene la colección de reservas de stock"""
    return database.stock_reservations
