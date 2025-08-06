"""
Handlers de eventos Kafka para la capa de aplicación del inventory service
Siguiendo principios DDD, estos handlers coordinan entre dominio e infraestructura
"""

import logging
from typing import Any

from shared.events import EventType
from shared.kafka_client import KafkaClient

from src.application.services import InventoryApplicationService
from src.infrastructure.database import get_db

logger = logging.getLogger(__name__)


class InventoryEventHandlers:
    """Handlers de eventos para el dominio de inventario"""

    def __init__(self, kafka_client: KafkaClient):
        self.kafka_client = kafka_client

    async def handle_order_created(self, event_data: dict[str, Any]) -> None:
        """Handler para evento de orden creada"""
        try:
            order_id = event_data.get("data", {}).get("order_id")
            items = event_data.get("data", {}).get("items", [])

            if not order_id or not items:
                logger.warning(
                    f"Datos incompletos en evento order.created: {event_data}"
                )
                return

            async for db in get_db():
                inventory_service = InventoryApplicationService(db, self.kafka_client)
                success = await inventory_service.reserve_inventory_for_order(
                    order_id, items
                )
                if success:
                    logger.info(
                        f"Inventario reservado exitosamente para orden {order_id}"
                    )
                else:
                    logger.warning(
                        f"Fallo al reservar inventario para orden {order_id} - "
                        f"La orden será cancelada automáticamente"
                    )
                break

        except Exception as e:
            logger.error(f"Error manejando evento de orden creada: {e}")
            # En caso de error crítico, también podríamos publicar un evento de cancelación
            # pero por ahora solo loggeamos el error

    async def handle_order_cancelled(self, event_data: dict[str, Any]) -> None:
        """Handler para evento de orden cancelada"""
        try:
            order_id = event_data.get("data", {}).get("order_id")
            reason = event_data.get("data", {}).get("reason", "Sin razón especificada")

            if not order_id:
                logger.warning(
                    f"Datos incompletos en evento order.cancelled: {event_data}"
                )
                return

            async for db in get_db():
                inventory_service = InventoryApplicationService(db, self.kafka_client)
                success = await inventory_service.release_inventory_for_order(
                    order_id, reason
                )
                if success:
                    logger.info(
                        f"Inventario liberado exitosamente para orden cancelada {order_id}"
                    )
                else:
                    logger.warning(f"Fallo al liberar inventario para orden {order_id}")
                break

        except Exception as e:
            logger.error(f"Error manejando evento de orden cancelada: {e}")

    async def handle_order_paid(self, event_data: dict[str, Any]) -> None:
        """Handler para evento de orden pagada"""
        try:
            order_id = event_data.get("data", {}).get("order_id")
            payment_id = event_data.get("data", {}).get("payment_id")

            if not order_id or not payment_id:
                logger.warning(f"Datos incompletos en evento order.paid: {event_data}")
                return

            async for db in get_db():
                inventory_service = InventoryApplicationService(db, self.kafka_client)
                success = await inventory_service.confirm_inventory_for_order(
                    order_id, payment_id
                )
                if success:
                    logger.info(
                        f"Inventario confirmado exitosamente para orden pagada {order_id}"
                    )
                else:
                    logger.warning(
                        f"Fallo al confirmar inventario para orden {order_id}"
                    )
                break

        except Exception as e:
            logger.error(f"Error manejando evento de orden pagada: {e}")


async def setup_event_handlers(kafka_client: KafkaClient) -> InventoryEventHandlers:
    """Configura y retorna los handlers de eventos"""
    handlers = InventoryEventHandlers(kafka_client)

    # Configurar handlers para diferentes tipos de eventos
    event_handlers = {
        EventType.ORDER_CREATED.value: handlers.handle_order_created,
        EventType.ORDER_CANCELLED.value: handlers.handle_order_cancelled,
        EventType.ORDER_PAID.value: handlers.handle_order_paid,
    }

    return handlers, event_handlers
