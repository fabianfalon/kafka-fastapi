"""
Handlers de eventos Kafka para la capa de aplicación
"""

import logging
from typing import Any

from shared.events import EventType
from shared.kafka_client import KafkaClient

from src.application.services import OrderApplicationService
from src.infrastructure.database import get_db

logger = logging.getLogger(__name__)


class OrderEventHandlers:
    """Handlers de eventos para el dominio de órdenes"""

    def __init__(self, kafka_client: KafkaClient):
        self.kafka_client = kafka_client

    async def handle_payment_processed(self, event_data: dict[str, Any]) -> None:
        """Handler para evento de pago procesado"""
        try:
            order_id = event_data.get("data", {}).get("order_id")
            payment_id = event_data.get("data", {}).get("payment_id")

            if not order_id or not payment_id:
                logger.warning(
                    f"Datos incompletos en evento payment.processed: {event_data}"
                )
                return

            async for session in get_db():
                order_service = OrderApplicationService(session, self.kafka_client)
                await order_service.process_payment(order_id, payment_id)
                break

            logger.info(f"Pago procesado exitosamente para orden {order_id}")

        except Exception as e:
            logger.error(f"Error procesando pago para orden {order_id}: {e}")

    async def handle_payment_failed(self, event_data: dict[str, Any]) -> None:
        """Handler para evento de pago fallido"""
        try:
            order_id = event_data.get("data", {}).get("order_id")
            error_message = event_data.get("data", {}).get(
                "error_message", "Error desconocido"
            )

            if not order_id:
                logger.warning(
                    f"Datos incompletos en evento payment.failed: {event_data}"
                )
                return

            async for session in get_db():
                order_service = OrderApplicationService(session, self.kafka_client)
                await order_service.handle_payment_failed(order_id, error_message)
                break

            logger.info(f"Pago fallido manejado para orden {order_id}")

        except Exception as e:
            logger.error(f"Error manejando fallo de pago para orden {order_id}: {e}")

    async def handle_inventory_reserved(self, event_data: dict[str, Any]) -> None:
        """Handler para evento de inventario reservado"""
        try:
            order_id = event_data.get("data", {}).get("order_id")

            if not order_id:
                logger.warning(
                    f"Datos incompletos en evento inventory.reserved: {event_data}"
                )
                return

            async for session in get_db():
                order_service = OrderApplicationService(session, self.kafka_client)
                await order_service.handle_inventory_reserved(order_id)
                break

            logger.info(f"Inventario reservado confirmado para orden {order_id}")

        except Exception as e:
            logger.error(
                f"Error confirmando reserva de inventario para orden {order_id}: {e}"
            )

    async def handle_inventory_released(self, event_data: dict[str, Any]) -> None:
        """Handler para evento de inventario liberado"""
        try:
            order_id = event_data.get("data", {}).get("order_id")
            reason = event_data.get("data", {}).get("reason", "Sin razón especificada")

            if not order_id:
                logger.warning(
                    f"Datos incompletos en evento inventory.released: {event_data}"
                )
                return

            async for session in get_db():
                order_service = OrderApplicationService(session, self.kafka_client)
                await order_service.handle_inventory_released(order_id, reason)
                break

            logger.info(f"Inventario liberado manejado para orden {order_id}")

        except Exception as e:
            logger.error(
                f"Error manejando liberación de inventario para orden {order_id}: {e}"
            )

    async def handle_order_cancelled(self, event_data: dict[str, Any]) -> None:
        """Handler para evento de orden cancelada (puede venir del inventory service)"""
        try:
            order_id = event_data.get("data", {}).get("order_id")
            reason = event_data.get("data", {}).get("reason", "Sin razón especificada")
            cancelled_by = event_data.get("data", {}).get("cancelled_by", "unknown")
            validation_errors = event_data.get("data", {}).get("validation_errors", [])

            if not order_id:
                logger.warning(
                    f"Datos incompletos en evento order.cancelled: {event_data}"
                )
                return

            async for session in get_db():
                order_service = OrderApplicationService(session, self.kafka_client)
                await order_service.handle_order_cancelled(
                    order_id, reason, cancelled_by, validation_errors
                )
                break

            logger.info(
                f"Orden cancelada manejada: {order_id} por {cancelled_by} - Razón: {reason}"
            )
            if validation_errors:
                logger.info(f"Errores de validación: {validation_errors}")

        except Exception as e:
            logger.error(f"Error manejando cancelación de orden {order_id}: {e}")


async def setup_event_handlers(kafka_client: KafkaClient) -> OrderEventHandlers:
    """Configura y retorna los handlers de eventos"""
    handlers = OrderEventHandlers(kafka_client)

    # Configurar handlers para diferentes tipos de eventos
    event_handlers = {
        EventType.PAYMENT_PROCESSED.value: handlers.handle_payment_processed,
        EventType.PAYMENT_FAILED.value: handlers.handle_payment_failed,
        EventType.INVENTORY_RESERVED.value: handlers.handle_inventory_reserved,
        EventType.INVENTORY_RELEASED.value: handlers.handle_inventory_released,
        EventType.ORDER_CANCELLED.value: handlers.handle_order_cancelled,
    }

    return handlers, event_handlers
