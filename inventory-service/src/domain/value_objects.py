import uuid
from dataclasses import dataclass
from enum import Enum


class ProductStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    DISCONTINUED = "discontinued"


class ReservationStatus(str, Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    EXPIRED = "expired"
    CANCELLED = "cancelled"


@dataclass(frozen=True)
class ProductId:
    """Value object para ID de producto"""

    value: str

    def __post_init__(self):
        if not self.value:
            raise ValueError("Product ID cannot be empty")


@dataclass(frozen=True)
class SKU:
    """Value object para SKU de producto"""

    value: str

    def __post_init__(self):
        if not self.value:
            raise ValueError("SKU cannot be empty")
        if len(self.value) < 3:
            raise ValueError("SKU must be at least 3 characters long")


@dataclass(frozen=True)
class Money:
    """Value object para dinero"""

    amount: float
    currency: str = "USD"

    def __post_init__(self):
        if self.amount < 0:
            raise ValueError("Amount cannot be negative")
        if not self.currency:
            raise ValueError("Currency cannot be empty")

    def add(self, other: "Money") -> "Money":
        if self.currency != other.currency:
            raise ValueError("Cannot add money with different currencies")
        return Money(self.amount + other.amount, self.currency)

    def multiply(self, factor: float) -> "Money":
        return Money(self.amount * factor, self.currency)


@dataclass(frozen=True)
class Quantity:
    """Value object para cantidad"""

    value: int

    def __post_init__(self):
        if self.value < 0:
            raise ValueError("Quantity cannot be negative")

    def add(self, other: "Quantity") -> "Quantity":
        return Quantity(self.value + other.value)

    def subtract(self, other: "Quantity") -> "Quantity":
        result = self.value - other.value
        if result < 0:
            raise ValueError("Result cannot be negative")
        return Quantity(result)

    def is_greater_than(self, other: "Quantity") -> bool:
        return self.value > other.value

    def is_greater_than_or_equal(self, other: "Quantity") -> bool:
        return self.value >= other.value


@dataclass(frozen=True)
class OrderId:
    """Value object para ID de orden"""

    value: str

    def __post_init__(self):
        if not self.value:
            raise ValueError("Order ID cannot be empty")


@dataclass(frozen=True)
class ReservationId:
    """Value object para ID de reserva"""

    value: str

    def __post_init__(self):
        if not self.value:
            raise ValueError("Reservation ID cannot be empty")


class ValueObjectFactory:
    """Factory para crear value objects"""

    @staticmethod
    def create_product_id() -> ProductId:
        return ProductId(str(uuid.uuid4()))

    @staticmethod
    def create_sku(sku: str) -> SKU:
        return SKU(sku)

    @staticmethod
    def create_money(amount: float, currency: str = "USD") -> Money:
        return Money(amount, currency)

    @staticmethod
    def create_quantity(value: int) -> Quantity:
        return Quantity(value)

    @staticmethod
    def create_order_id(order_id: str) -> OrderId:
        return OrderId(order_id)

    @staticmethod
    def create_reservation_id() -> ReservationId:
        return ReservationId(str(uuid.uuid4()))
