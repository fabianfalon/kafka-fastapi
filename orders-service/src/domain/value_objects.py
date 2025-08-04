"""
Value Objects del dominio de órdenes
Estos son objetos de valor puros sin dependencias de framework
"""

import uuid
from dataclasses import dataclass
from enum import Enum


class OrderStatus(str, Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    PAID = "paid"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"


@dataclass(frozen=True)
class OrderId:
    """Value object para ID de orden"""

    value: str

    def __post_init__(self):
        if not self.value:
            raise ValueError("Order ID cannot be empty")


@dataclass(frozen=True)
class CustomerId:
    """Value object para ID de cliente"""

    value: str

    def __post_init__(self):
        if not self.value:
            raise ValueError("Customer ID cannot be empty")


@dataclass(frozen=True)
class ProductId:
    """Value object para ID de producto"""

    value: str

    def __post_init__(self):
        if not self.value:
            raise ValueError("Product ID cannot be empty")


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

    def __lt__(self, other):
        if isinstance(other, Money):
            if self.currency != other.currency:
                raise ValueError("Cannot compare money with different currencies")
            return self.amount < other.amount
        elif isinstance(other, int | float):
            return self.amount < other
        else:
            return NotImplemented

    def __le__(self, other):
        if isinstance(other, Money):
            if self.currency != other.currency:
                raise ValueError("Cannot compare money with different currencies")
            return self.amount <= other.amount
        elif isinstance(other, int | float):
            return self.amount <= other
        else:
            return NotImplemented

    def __gt__(self, other):
        if isinstance(other, Money):
            if self.currency != other.currency:
                raise ValueError("Cannot compare money with different currencies")
            return self.amount > other.amount
        elif isinstance(other, int | float):
            return self.amount > other
        else:
            return NotImplemented

    def __ge__(self, other):
        if isinstance(other, Money):
            if self.currency != other.currency:
                raise ValueError("Cannot compare money with different currencies")
            return self.amount >= other.amount
        elif isinstance(other, int | float):
            return self.amount >= other
        else:
            return NotImplemented


@dataclass(frozen=True)
class Quantity:
    """Value object para cantidad"""

    value: int

    def __post_init__(self):
        if self.value <= 0:
            raise ValueError("Quantity must be greater than 0")

    def add(self, other: "Quantity") -> "Quantity":
        return Quantity(self.value + other.value)

    def multiply(self, factor: int) -> "Quantity":
        return Quantity(self.value * factor)

    def __lt__(self, other):
        if isinstance(other, Quantity):
            return self.value < other.value
        elif isinstance(other, int):
            return self.value < other
        else:
            return NotImplemented

    def __le__(self, other):
        if isinstance(other, Quantity):
            return self.value <= other.value
        elif isinstance(other, int):
            return self.value <= other
        else:
            return NotImplemented


@dataclass(frozen=True)
class Address:
    """Value object para dirección"""

    street: str
    city: str
    state: str
    postal_code: str
    country: str

    def __post_init__(self):
        if (
            not self.street
            or not self.city
            or not self.state
            or not self.postal_code
            or not self.country
        ):
            raise ValueError("All address fields are required")


@dataclass(frozen=True)
class PaymentId:
    """Value object para ID de pago"""

    value: str

    def __post_init__(self):
        if not self.value:
            raise ValueError("Payment ID cannot be empty")


@dataclass(frozen=True)
class OrderItem:
    """Value object para item de orden"""

    product_id: str
    quantity: int
    unit_price: Money
    product_name: str

    def __post_init__(self):
        if not self.product_id:
            raise ValueError("Product ID cannot be empty")
        if self.quantity <= 0:
            raise ValueError("Quantity must be greater than 0")
        if not self.product_name:
            raise ValueError("Product name cannot be empty")

    @property
    def total_price(self) -> Money:
        """Calcula el precio total del item"""
        return self.unit_price.multiply(self.quantity)


class ValueObjectFactory:
    """Factory para crear value objects"""

    @staticmethod
    def create_order_id() -> OrderId:
        return OrderId(str(uuid.uuid4()))

    @staticmethod
    def create_customer_id(customer_id: str) -> CustomerId:
        return CustomerId(customer_id)

    @staticmethod
    def create_product_id(product_id: str) -> ProductId:
        return ProductId(product_id)

    @staticmethod
    def create_money(amount: float, currency: str = "USD") -> Money:
        return Money(amount, currency)

    @staticmethod
    def create_quantity(value: int) -> Quantity:
        return Quantity(value)

    @staticmethod
    def create_address(
        street: str, city: str, state: str, postal_code: str, country: str
    ) -> Address:
        return Address(street, city, state, postal_code, country)

    @staticmethod
    def create_payment_id(payment_id: str) -> PaymentId:
        return PaymentId(payment_id)

    @staticmethod
    def create_order_item(
        product_id: str, quantity: int, unit_price: Money, product_name: str
    ) -> OrderItem:
        return OrderItem(product_id, quantity, unit_price, product_name)
