from abc import ABC, abstractmethod
from typing import List

from src.domain.entities import Product, StockReservation


class ProductRepository(ABC):
    """Repositorio abstracto para la gestión de productos"""

    @abstractmethod
    async def create(self, product: Product) -> Product:
        """Crea un nuevo producto"""
        pass

    @abstractmethod
    async def get_by_id(self, product_id: str) -> Product | None:
        """Obtiene un producto por ID"""
        pass

    @abstractmethod
    async def get_by_sku(self, sku: str) -> Product | None:
        """Obtiene un producto por SKU"""
        pass

    @abstractmethod
    async def get_all(self, skip: int = 0, limit: int = 100) -> List[Product]:
        """Obtiene todos los productos"""
        pass

    @abstractmethod
    async def get_low_stock_products(self) -> List[Product]:
        """Obtiene productos con stock bajo"""
        pass

    @abstractmethod
    async def update(self, product: Product) -> Product:
        """Actualiza un producto"""
        pass

    @abstractmethod
    async def delete(self, product_id: str) -> bool:
        """Elimina un producto"""
        pass

    @abstractmethod
    async def reserve_stock(self, product_id: str, quantity: int) -> bool:
        """Reserva stock de un producto"""
        pass

    @abstractmethod
    async def release_stock(self, product_id: str, quantity: int) -> bool:
        """Libera stock reservado de un producto"""
        pass

    @abstractmethod
    async def consume_stock(self, product_id: str, quantity: int) -> bool:
        """Consume stock de un producto (reservado y disponible)"""
        pass


class StockReservationRepository(ABC):
    """Repositorio abstracto para la gestión de reservas de stock"""

    @abstractmethod
    async def create(self, reservation: StockReservation) -> StockReservation:
        """Crea una nueva reserva de stock"""
        pass

    @abstractmethod
    async def get_by_id(self, reservation_id: str) -> StockReservation | None:
        """Obtiene una reserva por ID"""
        pass

    @abstractmethod
    async def get_by_order_id(self, order_id: str) -> List[StockReservation]:
        """Obtiene reservas por ID de orden"""
        pass

    @abstractmethod
    async def get_expired_reservations(self) -> List[StockReservation]:
        """Obtiene reservas expiradas"""
        pass

    @abstractmethod
    async def update(self, reservation: StockReservation) -> StockReservation:
        """Actualiza una reserva"""
        pass

    @abstractmethod
    async def delete(self, reservation_id: str) -> bool:
        """Elimina una reserva"""
        pass

    @abstractmethod
    async def delete_by_order_id(self, order_id: str) -> bool:
        """Elimina todas las reservas de una orden"""
        pass
