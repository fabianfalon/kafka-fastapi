"""
Entidades del dominio de órdenes
Estas son entidades puras sin dependencias de framework
"""

import uuid
from dataclasses import dataclass, field
from datetime import datetime

from .value_objects import (
    Address,
    CustomerId,
    Money,
    OrderId,
    OrderItem,
    OrderStatus,
    PaymentId,
)


@dataclass
class Order:
    """Entidad de dominio para órdenes"""

    id: OrderId
    customer_id: CustomerId
    items: list[OrderItem]
    shipping_address: Address
    status: OrderStatus = OrderStatus.PENDING
    total_amount: Money = field(init=False)
    billing_address: Address | None = None
    payment_id: PaymentId | None = None
    notes: str | None = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    def __post_init__(self):
        # Calcular total automáticamente
        total = Money(0, self.items[0].unit_price.currency if self.items else "USD")
        for item in self.items:
            total = total.add(item.total_price)
        object.__setattr__(self, "total_amount", total)

    @property
    def item_count(self) -> int:
        return sum(item.quantity for item in self.items)

    @property
    def is_paid(self) -> bool:
        return self.status in [
            OrderStatus.PAID,
            OrderStatus.SHIPPED,
            OrderStatus.DELIVERED,
        ]

    @property
    def is_cancelled(self) -> bool:
        return self.status == OrderStatus.CANCELLED

    def can_be_cancelled(self) -> bool:
        """Verifica si la orden puede ser cancelada"""
        return self.status in [OrderStatus.PENDING, OrderStatus.CONFIRMED]

    def add_item(self, item: OrderItem):
        """Agrega un item a la orden"""
        self.items.append(item)
        self._recalculate_total()
        self.updated_at = datetime.utcnow()

    def remove_item(self, product_id: str):
        """Remueve un item de la orden"""
        self.items = [item for item in self.items if item.product_id != product_id]
        self._recalculate_total()
        self.updated_at = datetime.utcnow()

    def update_status(self, new_status: OrderStatus):
        """Actualiza el estado de la orden"""
        self.status = new_status
        self.updated_at = datetime.utcnow()

    def mark_as_paid(self, payment_id: PaymentId):
        """Marca la orden como pagada"""
        self.status = OrderStatus.PAID
        self.payment_id = payment_id
        self.updated_at = datetime.utcnow()

    def cancel(self, reason: str = None):
        """Cancela la orden"""
        if not self.can_be_cancelled():
            raise ValueError("La orden no puede ser cancelada en su estado actual")

        self.status = OrderStatus.CANCELLED
        self.notes = f"Cancelled: {reason}" if reason else "Cancelled"
        self.updated_at = datetime.utcnow()

    def _recalculate_total(self):
        """Recalcula el total de la orden"""
        if not self.items:
            total = Money(0, "USD")
        else:
            total = Money(0, self.items[0].unit_price.currency)
            for item in self.items:
                total = total.add(item.total_price)
        object.__setattr__(self, "total_amount", total)


class OrderFactory:
    """Factory para crear órdenes"""

    @staticmethod
    def create_order(
        customer_id: str,
        items: list[OrderItem],
        shipping_address: Address,
        billing_address: Address | None = None,
        notes: str | None = None,
    ) -> Order:
        """Crea una nueva orden"""
        order_id = OrderId(str(uuid.uuid4()))
        customer_id_vo = CustomerId(customer_id)

        return Order(
            id=order_id,
            customer_id=customer_id_vo,
            items=items,
            shipping_address=shipping_address,
            billing_address=billing_address,
            notes=notes,
        )

    @staticmethod
    def create_order_item(
        product_id: str,
        quantity: int,
        unit_price: float,
        product_name: str,
        currency: str = "USD",
    ) -> OrderItem:
        """Crea un item de orden"""
        money = Money(unit_price, currency)
        return OrderItem(
            product_id=product_id,
            quantity=quantity,
            unit_price=money,
            product_name=product_name,
        )

    @staticmethod
    def create_address(
        street: str, city: str, state: str, postal_code: str, country: str
    ) -> Address:
        """Crea una dirección"""
        return Address(
            street=street,
            city=city,
            state=state,
            postal_code=postal_code,
            country=country,
        )
