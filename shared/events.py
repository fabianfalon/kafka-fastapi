from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class EventType(str, Enum):
    ORDER_CREATED = "order.created"
    ORDER_PAID = "order.paid"
    ORDER_CANCELLED = "order.cancelled"
    INVENTORY_RESERVED = "inventory.reserved"
    INVENTORY_RELEASED = "inventory.released"
    PAYMENT_PROCESSED = "payment.processed"
    PAYMENT_FAILED = "payment.failed"
    NOTIFICATION_SENT = "notification.sent"


class BaseEvent(BaseModel):
    event_id: str = Field(..., description="ID único del evento")
    event_type: EventType = Field(..., description="Tipo de evento")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    source_service: str = Field(..., description="Servicio que generó el evento")
    correlation_id: str = Field(..., description="ID de correlación para seguimiento")
    data: dict[str, Any] = Field(..., description="Datos del evento")


class OrderCreatedEvent(BaseEvent):
    event_type: EventType = EventType.ORDER_CREATED

    class OrderData(BaseModel):
        order_id: str
        customer_id: str
        items: list[dict[str, Any]]
        total_amount: float
        currency: str = "USD"

    data: OrderData


class OrderPaidEvent(BaseEvent):
    event_type: EventType = EventType.ORDER_PAID

    class PaymentData(BaseModel):
        order_id: str
        payment_id: str
        amount: float
        currency: str = "USD"
        payment_method: str

    data: PaymentData


class OrderCancelledEvent(BaseEvent):
    event_type: EventType = EventType.ORDER_CANCELLED

    class CancellationData(BaseModel):
        order_id: str
        reason: str
        cancelled_by: str

    data: CancellationData


class InventoryReservedEvent(BaseEvent):
    event_type: EventType = EventType.INVENTORY_RESERVED

    class InventoryData(BaseModel):
        order_id: str
        product_id: str
        quantity: int
        reserved_until: datetime

    data: InventoryData


class InventoryReleasedEvent(BaseEvent):
    event_type: EventType = EventType.INVENTORY_RELEASED

    class ReleaseData(BaseModel):
        order_id: str
        product_id: str
        quantity: int
        reason: str

    data: ReleaseData


class PaymentProcessedEvent(BaseEvent):
    event_type: EventType = EventType.PAYMENT_PROCESSED

    class ProcessedPaymentData(BaseModel):
        payment_id: str
        order_id: str
        amount: float
        status: str
        transaction_id: str

    data: ProcessedPaymentData


class PaymentFailedEvent(BaseEvent):
    event_type: EventType = EventType.PAYMENT_FAILED

    class FailedPaymentData(BaseModel):
        payment_id: str
        order_id: str
        amount: float
        error_message: str
        error_code: str

    data: FailedPaymentData


class NotificationSentEvent(BaseEvent):
    event_type: EventType = EventType.NOTIFICATION_SENT

    class NotificationData(BaseModel):
        notification_id: str
        user_id: str
        type: str  # email, sms, push
        subject: str
        message: str
        sent_at: datetime

    data: NotificationData


# Factory para crear eventos
class EventFactory:
    @staticmethod
    def create_event(
        event_type: EventType,
        data: dict[str, Any],
        source_service: str,
        correlation_id: str,
    ) -> BaseEvent:
        event_classes = {
            EventType.ORDER_CREATED: OrderCreatedEvent,
            EventType.ORDER_PAID: OrderPaidEvent,
            EventType.ORDER_CANCELLED: OrderCancelledEvent,
            EventType.INVENTORY_RESERVED: InventoryReservedEvent,
            EventType.INVENTORY_RELEASED: InventoryReleasedEvent,
            EventType.PAYMENT_PROCESSED: PaymentProcessedEvent,
            EventType.PAYMENT_FAILED: PaymentFailedEvent,
            EventType.NOTIFICATION_SENT: NotificationSentEvent,
        }

        event_class = event_classes.get(event_type)
        if not event_class:
            raise ValueError(f"Tipo de evento no soportado: {event_type}")

        return event_class(
            event_id=f"{event_type}_{datetime.utcnow().timestamp()}",
            event_type=event_type,
            source_service=source_service,
            correlation_id=correlation_id,
            data=data,
        )
