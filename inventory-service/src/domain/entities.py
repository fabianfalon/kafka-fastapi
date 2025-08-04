from dataclasses import dataclass, field
from datetime import datetime, timedelta

from .value_objects import (
    SKU,
    Money,
    OrderId,
    ProductId,
    ProductStatus,
    Quantity,
    ReservationId,
    ReservationStatus,
    ValueObjectFactory,
)


@dataclass
class Product:
    """Entidad de dominio para productos"""

    id: ProductId
    name: str
    sku: SKU
    price: Money
    stock_quantity: Quantity
    description: str | None = None
    reserved_quantity: Quantity = field(default_factory=lambda: Quantity(0))
    status: ProductStatus = ProductStatus.ACTIVE
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    @property
    def available_quantity(self) -> Quantity:
        """Cantidad disponible para venta"""
        return Quantity(self.stock_quantity.value - self.reserved_quantity.value)

    @property
    def is_low_stock(self) -> bool:
        """Verifica si el stock está bajo"""
        return self.available_quantity.value <= 10

    @property
    def is_out_of_stock(self) -> bool:
        """Verifica si está agotado"""
        return self.available_quantity.value <= 0

    def can_reserve(self, quantity: Quantity) -> bool:
        """Verifica si se puede reservar la cantidad especificada"""
        return (
            self.available_quantity.is_greater_than_or_equal(quantity)
            and self.status == ProductStatus.ACTIVE
        )

    def reserve_stock(self, quantity: Quantity):
        """Reserva stock del producto"""
        if not self.can_reserve(quantity):
            raise ValueError(
                f"No se puede reservar {quantity.value} unidades. "
                f"Disponible: {self.available_quantity.value}"
            )

        self.reserved_quantity = Quantity(self.reserved_quantity.value + quantity.value)
        self.updated_at = datetime.utcnow()

    def release_stock(self, quantity: Quantity):
        """Libera stock reservado"""
        if self.reserved_quantity.value < quantity.value:
            raise ValueError(
                f"No se puede liberar {quantity.value} unidades. "
                f"Reservado: {self.reserved_quantity.value}"
            )

        self.reserved_quantity = Quantity(self.reserved_quantity.value - quantity.value)
        self.updated_at = datetime.utcnow()

    def consume_stock(self, quantity: Quantity):
        """Consume stock (reservado y disponible)"""
        if self.reserved_quantity.value < quantity.value:
            raise ValueError(
                f"No se puede consumir {quantity.value} unidades. "
                f"Reservado: {self.reserved_quantity.value}"
            )

        self.reserved_quantity = Quantity(self.reserved_quantity.value - quantity.value)
        self.stock_quantity = Quantity(self.stock_quantity.value - quantity.value)
        self.updated_at = datetime.utcnow()

    def add_stock(self, quantity: Quantity):
        """Agrega stock al producto"""
        if quantity.value <= 0:
            raise ValueError("La cantidad debe ser mayor a 0")

        self.stock_quantity = Quantity(self.stock_quantity.value + quantity.value)
        self.updated_at = datetime.utcnow()


@dataclass
class StockReservation:
    """Entidad de dominio para reservas de stock"""

    id: ReservationId
    order_id: OrderId
    product_id: ProductId
    quantity: Quantity
    expires_at: datetime
    status: ReservationStatus = ReservationStatus.PENDING
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    @property
    def is_expired(self) -> bool:
        """Verifica si la reserva ha expirado"""
        return datetime.utcnow() > self.expires_at

    def confirm(self):
        """Confirma la reserva"""
        self.status = ReservationStatus.CONFIRMED
        self.updated_at = datetime.utcnow()

    def cancel(self):
        """Cancela la reserva"""
        self.status = ReservationStatus.CANCELLED
        self.updated_at = datetime.utcnow()

    def mark_as_expired(self):
        """Marca la reserva como expirada"""
        self.status = ReservationStatus.EXPIRED
        self.updated_at = datetime.utcnow()


class ProductFactory:
    """Factory para crear productos"""

    @staticmethod
    def create_product(
        name: str,
        sku: str,
        price: float,
        stock_quantity: int,
        description: str | None = None,
        currency: str = "USD",
    ) -> Product:
        """Crea un nuevo producto"""
        return Product(
            id=ValueObjectFactory.create_product_id(),
            name=name,
            sku=ValueObjectFactory.create_sku(sku),
            price=ValueObjectFactory.create_money(price, currency),
            stock_quantity=ValueObjectFactory.create_quantity(stock_quantity),
            description=description,
        )

    @staticmethod
    def create_stock_reservation(
        order_id: str, product_id: str, quantity: int, expires_in_minutes: int = 30
    ) -> StockReservation:
        """Crea una nueva reserva de stock"""
        return StockReservation(
            id=ValueObjectFactory.create_reservation_id(),
            order_id=ValueObjectFactory.create_order_id(order_id),
            product_id=ProductId(product_id),
            quantity=ValueObjectFactory.create_quantity(quantity),
            expires_at=datetime.utcnow() + timedelta(minutes=expires_in_minutes),
        )
