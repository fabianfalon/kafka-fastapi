import json
from datetime import datetime
from typing import List

from shared.events import BaseEvent
from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.domain.entities import Order
from src.domain.value_objects import (
    CustomerId,
    OrderId,
    OrderStatus,
    PaymentId,
    ValueObjectFactory,
)
from src.infrastructure.database import OrderEventModel, OrderItemModel, OrderModel


class OrderRepository:
    """Repositorio para operaciones de órdenes"""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, order: Order) -> Order:
        """Crea una nueva orden en la base de datos"""

        order_model = OrderModel(
            id=order.id.value,
            customer_id=order.customer_id.value,
            status=order.status.value,
            total_amount=order.total_amount.amount,
            currency=order.total_amount.currency,
            shipping_address=json.dumps(
                {
                    "street": order.shipping_address.street,
                    "city": order.shipping_address.city,
                    "state": order.shipping_address.state,
                    "postal_code": order.shipping_address.postal_code,
                    "country": order.shipping_address.country,
                }
            ),
            billing_address=json.dumps(
                {
                    "street": order.billing_address.street,
                    "city": order.billing_address.city,
                    "state": order.billing_address.state,
                    "postal_code": order.billing_address.postal_code,
                    "country": order.billing_address.country,
                }
            )
            if order.billing_address
            else None,
            payment_id=order.payment_id.value if order.payment_id else None,
            notes=order.notes,
            created_at=order.created_at,
            updated_at=order.updated_at,
        )

        self.session.add(order_model)

        # Crear modelos de items
        for item in order.items:
            item_model = OrderItemModel(
                order_id=order.id.value,
                product_id=item.product_id,
                quantity=item.quantity,
                unit_price=item.unit_price.amount,
                product_name=item.product_name,
            )
            self.session.add(item_model)

        await self.session.commit()
        return order

    async def get_by_id(self, order_id: str) -> Order | None:
        """Obtiene una orden por ID"""
        stmt = select(OrderModel).where(OrderModel.id == order_id)
        result = await self.session.execute(stmt)
        order_model = result.scalar_one_or_none()

        if not order_model:
            return None

        # Obtener items
        items_stmt = select(OrderItemModel).where(OrderItemModel.order_id == order_id)
        items_result = await self.session.execute(items_stmt)
        items_models = items_result.scalars().all()

        # Convertir a entidad de dominio
        items = []
        for item_model in items_models:
            unit_price = ValueObjectFactory.create_money(item_model.unit_price)
            item = ValueObjectFactory.create_order_item(
                product_id=item_model.product_id,
                quantity=item_model.quantity,
                unit_price=unit_price,
                product_name=item_model.product_name,
            )
            items.append(item)

        # Reconstruir direcciones
        shipping_address_data = json.loads(order_model.shipping_address)
        shipping_address = ValueObjectFactory.create_address(
            street=shipping_address_data["street"],
            city=shipping_address_data["city"],
            state=shipping_address_data["state"],
            postal_code=shipping_address_data["postal_code"],
            country=shipping_address_data["country"],
        )

        billing_address = None
        if order_model.billing_address:
            billing_address_data = json.loads(order_model.billing_address)
            billing_address = ValueObjectFactory.create_address(
                street=billing_address_data["street"],
                city=billing_address_data["city"],
                state=billing_address_data["state"],
                postal_code=billing_address_data["postal_code"],
                country=billing_address_data["country"],
            )

        # Crear entidad de dominio
        order = Order(
            id=OrderId(str(order_model.id)),
            customer_id=CustomerId(order_model.customer_id),
            items=items,
            status=OrderStatus(order_model.status),
            shipping_address=shipping_address,
            billing_address=billing_address,
            payment_id=PaymentId(order_model.payment_id)
            if order_model.payment_id
            else None,
            notes=order_model.notes,
            created_at=order_model.created_at,
            updated_at=order_model.updated_at,
        )

        return order

    async def get_by_customer_id(self, customer_id: str) -> list[Order]:
        """Obtiene todas las órdenes de un cliente"""
        stmt = select(OrderModel).where(OrderModel.customer_id == customer_id)
        result = await self.session.execute(stmt)
        order_models = result.scalars().all()

        orders = []
        for order_model in order_models:
            order = await self.get_by_id(str(order_model.id))
            if order:
                orders.append(order)

        return orders

    async def update(self, order: Order) -> Order:
        """Actualiza una orden existente"""
        stmt = (
            update(OrderModel)
            .where(OrderModel.id == order.id.value)
            .values(
                status=order.status.value,
                total_amount=order.total_amount.amount,
                payment_id=order.payment_id.value if order.payment_id else None,
                notes=order.notes,
                updated_at=datetime.utcnow(),
            )
        )

        await self.session.execute(stmt)
        await self.session.commit()
        return order

    async def delete(self, order_id: str) -> bool:
        """Elimina una orden"""
        # Eliminar items primero
        items_stmt = delete(OrderItemModel).where(OrderItemModel.order_id == order_id)
        await self.session.execute(items_stmt)

        # Eliminar orden
        order_stmt = delete(OrderModel).where(OrderModel.id == order_id)
        result = await self.session.execute(order_stmt)
        await self.session.commit()

        return result.rowcount > 0

    async def get_pending_orders(self) -> List[Order]:
        """Obtiene todas las órdenes pendientes"""
        stmt = select(OrderModel).where(OrderModel.status == OrderStatus.PENDING.value)
        result = await self.session.execute(stmt)
        order_models = result.scalars().all()

        orders = []
        for order_model in order_models:
            order = await self.get_by_id(str(order_model.id))
            if order:
                orders.append(order)

        return orders


class OrderEventRepository:
    """Repositorio para eventos de dominio"""

    def __init__(self, session: AsyncSession):
        self.session = session

    def _serialize_datetime_fields(self, obj):
        """Convierte campos datetime a string ISO recursivamente"""
        if isinstance(obj, dict):
            return {
                key: self._serialize_datetime_fields(value)
                for key, value in obj.items()
            }
        elif isinstance(obj, list):
            return [self._serialize_datetime_fields(item) for item in obj]
        elif hasattr(obj, "isoformat") and callable(obj.isoformat):  # Es un datetime
            return obj.isoformat()
        elif isinstance(obj, datetime):  # Verificación explícita
            return obj.isoformat()
        else:
            return obj

    async def save_event(self, order_id: str, event: BaseEvent) -> None:
        """Guarda un evento de dominio"""
        # Convertir el evento a diccionario y manejar datetime
        event_dict = event.model_dump()
        # Convertir todos los campos datetime a string ISO
        event_dict = self._serialize_datetime_fields(event_dict)

        event_model = OrderEventModel(
            order_id=order_id,
            event_type=event.event_type.value,
            event_data=json.dumps(event_dict),
            correlation_id=event.correlation_id,
        )

        self.session.add(event_model)
        await self.session.commit()

    async def get_events_by_order_id(self, order_id: str) -> list[BaseEvent]:
        """Obtiene todos los eventos de una orden"""
        stmt = select(OrderEventModel).where(OrderEventModel.order_id == order_id)
        result = await self.session.execute(stmt)
        event_models = result.scalars().all()

        events = []
        for event_model in event_models:
            event_data = json.loads(event_model.event_data)
            # Aquí necesitarías reconstruir el evento específico basado en event_type
            # Por simplicidad, retornamos el diccionario
            events.append(event_data)

        return events

    async def get_events_by_correlation_id(
        self, correlation_id: str
    ) -> list[BaseEvent]:
        """Obtiene todos los eventos de una correlación específica"""
        stmt = select(OrderEventModel).where(
            OrderEventModel.correlation_id == correlation_id
        )
        result = await self.session.execute(stmt)
        event_models = result.scalars().all()

        events = []
        for event_model in event_models:
            event_data = json.loads(event_model.event_data)
            events.append(event_data)

        return events
