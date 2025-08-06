"""
Capa de infraestructura del Inventory Service

Esta capa contiene las implementaciones concretas de:
- Repositorios MongoDB
- Configuración de base de datos
- Inyección de dependencias
"""

from .dependencies import (
    get_product_repository,
    get_product_repository_with_db,
    get_stock_reservation_repository,
    get_stock_reservation_repository_with_db,
)
from .product_repository import MongoProductRepository
from .stock_reservation_repository import MongoStockReservationRepository

__all__ = [
    "MongoProductRepository",
    "MongoStockReservationRepository",
    "get_product_repository",
    "get_product_repository_with_db",
    "get_stock_reservation_repository",
    "get_stock_reservation_repository_with_db",
]
