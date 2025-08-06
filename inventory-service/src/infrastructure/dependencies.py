from motor.motor_asyncio import AsyncIOMotorDatabase

from src.domain.repositories import ProductRepository, StockReservationRepository
from src.infrastructure.database import get_db as get_database
from src.infrastructure.product_repository import MongoProductRepository
from src.infrastructure.stock_reservation_repository import (
    MongoStockReservationRepository,
)


def get_product_repository() -> ProductRepository:
    """Retorna una instancia del repositorio de productos"""
    db = get_database()
    return MongoProductRepository(db)


def get_stock_reservation_repository() -> StockReservationRepository:
    """Retorna una instancia del repositorio de reservas de stock"""
    db = get_database()
    return MongoStockReservationRepository(db)


def get_product_repository_with_db(db: AsyncIOMotorDatabase) -> ProductRepository:
    """Retorna una instancia del repositorio de productos con una conexión específica"""
    return MongoProductRepository(db)


def get_stock_reservation_repository_with_db(
    db: AsyncIOMotorDatabase,
) -> StockReservationRepository:
    """Retorna una instancia del repositorio de reservas con una conexión específica"""
    return MongoStockReservationRepository(db)
