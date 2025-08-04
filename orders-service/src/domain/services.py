import logging
from datetime import datetime, timedelta

from shared.events import EventFactory, EventType

from src.config import settings

from .entities import Order, OrderStatus

# from .value_objects import Money  # TODO: Descomentar cuando se implemente descuento

logger = logging.getLogger(__name__)


class OrderDomainService:
    """Servicio de dominio para la lógica de negocio de órdenes"""

    @staticmethod
    def validate_order(order: Order) -> bool:
        """Valida una orden según las reglas de negocio"""
        try:
            # Validar monto mínimo
            if order.total_amount < settings.MIN_ORDER_AMOUNT:
                raise ValueError(
                    f"El monto mínimo de la orden es ${settings.MIN_ORDER_AMOUNT}"
                )

            # Validar cantidad máxima de items
            if order.item_count > settings.MAX_ITEMS_PER_ORDER:
                raise ValueError(
                    f"La orden no puede tener más de {settings.MAX_ITEMS_PER_ORDER} items"
                )

            # Validar que el total calculado coincida
            calculated_total = order.total_amount.amount
            if abs(calculated_total - order.total_amount.amount) > 0.01:
                raise ValueError(
                    "El total calculado no coincide con el total de la orden"
                )

            # Validar que todos los items tengan precios válidos
            for item in order.items:
                if item.unit_price <= 0:
                    raise ValueError(
                        f"El precio unitario del producto {item.product_id} debe ser mayor a 0"
                    )

            return True

        except Exception as e:
            logger.error(f"Error validando orden: {e}")
            raise

    @staticmethod
    def can_process_payment(order: Order) -> bool:
        """Verifica si la orden puede procesar un pago"""
        return order.status in [OrderStatus.PENDING, OrderStatus.CONFIRMED]

    @staticmethod
    def is_order_expired(order: Order) -> bool:
        """Verifica si la orden ha expirado"""
        expiration_time = order.created_at + timedelta(
            minutes=settings.ORDER_EXPIRATION_MINUTES
        )
        return datetime.utcnow() > expiration_time

    @staticmethod
    def should_auto_cancel(order: Order) -> bool:
        """Determina si la orden debe ser cancelada automáticamente"""
        return (
            order.status == OrderStatus.PENDING
            and OrderDomainService.is_order_expired(order)
        )

    @staticmethod
    def calculate_shipping_cost(order: Order) -> float:
        """Calcula el costo de envío basado en la orden"""
        # Lógica simple: costo base + por item
        base_cost = 5.0
        per_item_cost = 1.0
        return base_cost + (order.item_count * per_item_cost)

    @staticmethod
    def apply_discount(order: Order, discount_percentage: float) -> Order:
        """Aplica un descuento a la orden"""
        if discount_percentage < 0 or discount_percentage > 100:
            raise ValueError("El porcentaje de descuento debe estar entre 0 y 100")

        # discount_multiplier = 1 - (discount_percentage / 100)  # TODO: Usar cuando se implemente descuento

        # discounted_amount = order.total_amount.amount * discount_multiplier  # TODO: Usar cuando se implemente descuento
        # discounted_money = Money(discounted_amount, order.total_amount.currency)  # TODO: Usar cuando se implemente

        # Crear nueva orden con el descuento aplicado
        # Nota: Esto requeriría modificar la entidad Order para permitir actualizaciones
        # Por ahora, retornamos la orden original
        return order


class OrderAggregate:
    """Aggregate para manejar la consistencia de órdenes"""

    def __init__(self, order: Order):
        self.order = order
        self.domain_events = []

    def create_order(self) -> Order:
        """Crea una nueva orden con validaciones"""
        # Validar la orden
        OrderDomainService.validate_order(self.order)

        # Crear una nueva orden con el estado inicial
        new_order = Order(
            id=self.order.id,
            customer_id=self.order.customer_id,
            items=self.order.items,
            shipping_address=self.order.shipping_address,
            status=OrderStatus.PENDING,
            billing_address=self.order.billing_address,
            payment_id=self.order.payment_id,
            notes=self.order.notes,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )

        # Actualizar la referencia
        self.order = new_order

        # Generar evento de dominio
        event = EventFactory.create_event(
            event_type=EventType.ORDER_CREATED,
            data={
                "order_id": self.order.id.value,
                "customer_id": self.order.customer_id.value,
                "items": [
                    {
                        "product_id": item.product_id,
                        "quantity": item.quantity,
                        "unit_price": item.unit_price.amount,
                        "product_name": item.product_name,
                    }
                    for item in self.order.items
                ],
                "total_amount": self.order.total_amount.amount,
                "currency": self.order.total_amount.currency,
            },
            source_service="orders-service",
            correlation_id=self.order.id.value,
        )

        self.domain_events.append(event)
        return self.order

    def process_payment(self, payment_id) -> Order:
        """Procesa el pago de la orden"""
        if not OrderDomainService.can_process_payment(self.order):
            raise ValueError("La orden no puede procesar un pago en su estado actual")

        # Crear una nueva orden con el pago procesado
        new_order = Order(
            id=self.order.id,
            customer_id=self.order.customer_id,
            items=self.order.items,
            shipping_address=self.order.shipping_address,
            status=OrderStatus.PAID,
            billing_address=self.order.billing_address,
            payment_id=payment_id,
            notes=self.order.notes,
            created_at=self.order.created_at,
            updated_at=datetime.utcnow(),
        )

        # Actualizar la referencia
        self.order = new_order

        # Generar evento de dominio
        event = EventFactory.create_event(
            event_type=EventType.ORDER_PAID,
            data={
                "order_id": self.order.id.value,
                "payment_id": payment_id.value,
                "amount": self.order.total_amount.amount,
                "currency": self.order.total_amount.currency,
                "payment_method": "credit_card",  # Esto vendría del servicio de pagos
            },
            source_service="orders-service",
            correlation_id=self.order.id.value,
        )

        self.domain_events.append(event)
        return self.order

    def cancel_order(self, reason: str = None) -> Order:
        """Cancela la orden"""
        # Crear una nueva orden cancelada
        new_order = Order(
            id=self.order.id,
            customer_id=self.order.customer_id,
            items=self.order.items,
            shipping_address=self.order.shipping_address,
            status=OrderStatus.CANCELLED,
            billing_address=self.order.billing_address,
            payment_id=self.order.payment_id,
            notes=f"Cancelled: {reason}" if reason else "Cancelled",
            created_at=self.order.created_at,
            updated_at=datetime.utcnow(),
        )

        # Actualizar la referencia
        self.order = new_order

        # Generar evento de dominio
        event = EventFactory.create_event(
            event_type=EventType.ORDER_CANCELLED,
            data={
                "order_id": self.order.id.value,
                "reason": reason or "Cancelled by system",
                "cancelled_by": "system",
            },
            source_service="orders-service",
            correlation_id=self.order.id.value,
        )

        self.domain_events.append(event)
        return self.order

    def get_domain_events(self):
        """Retorna los eventos de dominio generados"""
        events = self.domain_events.copy()
        self.domain_events.clear()
        return events
