import logging
from datetime import datetime
from typing import List

from shared.kafka_client import KafkaClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.domain.entities import Order
from src.domain.services import OrderAggregate, OrderDomainService
from src.domain.value_objects import OrderStatus, PaymentId
from src.infrastructure.repositories import OrderEventRepository, OrderRepository

logger = logging.getLogger(__name__)


class OrderApplicationService:
    """Servicio de aplicación para casos de uso de órdenes"""

    def __init__(self, session: AsyncSession, kafka_client: KafkaClient):
        self.session = session
        self.kafka_client = kafka_client
        self.order_repository = OrderRepository(session)
        self.event_repository = OrderEventRepository(session)

    async def create_order(self, order: Order) -> Order:
        """Caso de uso: Crear una nueva orden"""
        try:
            # Crear aggregate
            aggregate = OrderAggregate(order)

            # Ejecutar lógica de dominio
            created_order = aggregate.create()

            # Guardar en base de datos
            await self.order_repository.create(created_order)

            # Publicar eventos de dominio
            domain_events = aggregate.get_domain_events()
            for event in domain_events:
                await self.event_repository.save_event(created_order.id.value, event)
                await self.kafka_client.publish_event_async(event)

            logger.info(f"Orden creada exitosamente: {created_order.id.value}")
            return created_order

        except Exception as e:
            logger.error(f"Error creando orden: {e}")
            raise

    async def get_order(self, order_id: str) -> Order | None:
        """Caso de uso: Obtener una orden por ID"""
        try:
            return await self.order_repository.get_by_id(order_id)
        except Exception as e:
            logger.error(f"Error obteniendo orden {order_id}: {e}")
            raise

    async def get_customer_orders(self, customer_id: str) -> List[Order]:
        """Caso de uso: Obtener todas las órdenes de un cliente"""
        try:
            return await self.order_repository.get_by_customer_id(customer_id)
        except Exception as e:
            logger.error(f"Error obteniendo órdenes del cliente {customer_id}: {e}")
            raise

    async def process_payment(self, order_id: str, payment_id: str) -> Order:
        """Caso de uso: Procesar pago de una orden"""
        try:
            # Obtener orden
            order = await self.order_repository.get_by_id(order_id)
            if not order:
                raise ValueError(f"Orden no encontrada: {order_id}")

            aggregate = OrderAggregate(order)

            payment_id_vo = PaymentId(payment_id)
            updated_order = aggregate.process_payment(payment_id_vo)

            await self.order_repository.update(updated_order)

            # Publicar eventos de dominio
            domain_events = aggregate.get_domain_events()
            for event in domain_events:
                await self.event_repository.save_event(updated_order.id.value, event)
                await self.kafka_client.publish_event_async(event)

            logger.info(f"Pago procesado exitosamente para orden {order_id}")
            return updated_order

        except Exception as e:
            logger.error(f"Error procesando pago para orden {order_id}: {e}")
            raise

    async def cancel_order(self, order_id: str, reason: str = None) -> Order:
        """Caso de uso: Cancelar una orden"""
        try:
            order = await self.order_repository.get_by_id(order_id)
            if not order:
                raise ValueError(f"Orden no encontrada: {order_id}")

            # Crear aggregate
            aggregate = OrderAggregate(order)

            cancelled_order = aggregate.cancel(reason)

            await self.order_repository.update(cancelled_order)

            # Publicar eventos de dominio
            domain_events = aggregate.get_domain_events()
            for event in domain_events:
                await self.event_repository.save_event(cancelled_order.id.value, event)
                await self.kafka_client.publish_event_async(event)

            logger.info(f"Orden cancelada exitosamente: {order_id}")
            return cancelled_order

        except Exception as e:
            logger.error(f"Error cancelando orden {order_id}: {e}")
            raise

    async def handle_payment_failed(self, order_id: str, error_message: str) -> Order:
        """Caso de uso: Manejar fallo de pago"""
        try:
            order = await self.order_repository.get_by_id(order_id)
            if not order:
                raise ValueError(f"Orden no encontrada: {order_id}")

            # Cancelar orden por fallo de pago
            return await self.cancel_order(order_id, f"Fallo de pago: {error_message}")

        except Exception as e:
            logger.error(f"Error manejando fallo de pago para orden {order_id}: {e}")
            raise

    async def handle_inventory_reserved(self, order_id: str) -> Order:
        """Caso de uso: Manejar confirmación de inventario reservado"""
        try:
            # Obtener orden
            order = await self.order_repository.get_by_id(order_id)
            if not order:
                raise ValueError(f"Orden no encontrada: {order_id}")

            # Crear una nueva orden con estado confirmado
            updated_order = Order(
                id=order.id,
                customer_id=order.customer_id,
                items=order.items,
                shipping_address=order.shipping_address,
                status=OrderStatus.CONFIRMED,
                billing_address=order.billing_address,
                payment_id=order.payment_id,
                notes=order.notes,
                created_at=order.created_at,
                updated_at=datetime.utcnow(),
            )

            await self.order_repository.update(updated_order)

            logger.info(f"Inventario reservado para orden {order_id}")
            return updated_order

        except Exception as e:
            logger.error(
                f"Error manejando reserva de inventario para orden {order_id}: {e}"
            )
            raise

    async def handle_inventory_released(self, order_id: str, reason: str) -> Order:
        """Caso de uso: Manejar liberación de inventario"""
        try:
            # Obtener orden
            order = await self.order_repository.get_by_id(order_id)
            if not order:
                logger.warning(
                    f"Orden no encontrada para liberación de inventario: {order_id}"
                )
                return None

            aggregate = OrderAggregate(order)
            updated_order = aggregate.cancel()

            await self.order_repository.update(updated_order)

            # Publicar eventos de dominio
            domain_events = aggregate.get_domain_events()
            for event in domain_events:
                await self.event_repository.save_event(updated_order.id.value, event)
                await self.kafka_client.publish_event_async(event)

            logger.info(
                f"Orden cancelada por liberación de inventario: {order_id} - Razón: {reason}"
            )
            return updated_order

        except Exception as e:
            logger.error(
                f"Error manejando liberación de inventario para orden {order_id}: {e}"
            )
            raise

    async def handle_order_cancelled(
        self,
        order_id: str,
        reason: str,
        cancelled_by: str,
        validation_errors: list[str] = None,
    ) -> Order:
        """Caso de uso: Manejar cancelación automática de orden (desde inventory service)"""
        try:
            order = await self.order_repository.get_by_id(order_id)
            if not order:
                logger.warning(
                    f"Orden no encontrada para cancelación automática: {order_id}"
                )
                return None

            # Verificar que la orden no esté ya cancelada
            if order.status == OrderStatus.CANCELLED:
                logger.info(
                    f"Orden {order_id} ya está cancelada, omitiendo cancelación automática"
                )
                return order

            aggregate = OrderAggregate(order)
            updated_order = aggregate.cancel()

            await self.order_repository.update(updated_order)

            domain_events = aggregate.get_domain_events()
            for event in domain_events:
                await self.event_repository.save_event(updated_order.id.value, event)
                await self.kafka_client.publish_event_async(event)

            logger.info(
                f"Orden cancelada automáticamente: {order_id} "
                f"por {cancelled_by} - Razón: {reason}"
            )

            if validation_errors:
                logger.info(
                    f"Errores de validación que causaron la cancelación: {validation_errors}"
                )

            return updated_order

        except Exception as e:
            logger.error(
                f"Error manejando cancelación automática para orden {order_id}: {e}"
            )
            raise

    async def get_pending_orders(self) -> List[Order]:
        """Caso de uso: Obtener órdenes pendientes"""
        try:
            return await self.order_repository.get_pending_orders()
        except Exception as e:
            logger.error(f"Error obteniendo órdenes pendientes: {e}")
            raise

    async def cleanup_expired_orders(self) -> int:
        """Caso de uso: Limpiar órdenes expiradas"""
        try:
            pending_orders = await self.order_repository.get_pending_orders()
            cancelled_count = 0

            for order in pending_orders:
                if OrderDomainService.should_auto_cancel(order):
                    await self.cancel_order(
                        order.id.value, "Orden expirada automáticamente"
                    )
                    cancelled_count += 1

            logger.info(f"Se cancelaron {cancelled_count} órdenes expiradas")
            return cancelled_count

        except Exception as e:
            logger.error(f"Error limpiando órdenes expiradas: {e}")
            raise
