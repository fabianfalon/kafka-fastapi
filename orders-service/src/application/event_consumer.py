"""
Consumidor de eventos Kafka para la capa de aplicación
Siguiendo principios DDD, este consumidor coordina entre infraestructura y aplicación
"""

import logging
from typing import Any

from shared.events import EventType
from shared.kafka_client import KafkaClient

from .event_handlers import setup_event_handlers

logger = logging.getLogger(__name__)


class OrderEventConsumer:
    """Consumidor de eventos para el dominio de órdenes"""

    def __init__(self, kafka_client: KafkaClient):
        self.kafka_client = kafka_client
        self.handlers = None
        self.event_handlers = None

    async def setup(self):
        """Configura los handlers de eventos"""
        self.handlers, self.event_handlers = await setup_event_handlers(
            self.kafka_client
        )

    async def start_consuming(self):
        """Inicia el consumo de eventos de Kafka"""
        try:
            # Topics a escuchar
            topics = [
                EventType.PAYMENT_PROCESSED.value,
                EventType.PAYMENT_FAILED.value,
                EventType.INVENTORY_RESERVED.value,
                EventType.INVENTORY_RELEASED.value,
                EventType.ORDER_CANCELLED.value,  # Para cancelaciones automáticas desde inventory
            ]

            logger.info(f"Iniciando consumo de eventos en topics: {topics}")

            # Consumir eventos
            await self.kafka_client.consume_events_async(topics, self._event_handler)

        except Exception as e:
            logger.error(f"Error consumiendo eventos de Kafka: {e}")
            raise

    async def _event_handler(self, event_data: dict[str, Any]) -> None:
        """Handler genérico para eventos"""
        try:
            event_type = event_data.get("event_type")
            logger.info(f"📥 Evento recibido: {event_type}")
            logger.debug(f"📋 Event data: {event_data}")

            handler = self.event_handlers.get(event_type)

            if handler:
                logger.info(f"🎯 Handler encontrado para evento: {event_type}")
                logger.debug(f"🔧 Ejecutando handler: {handler.__name__}")
                await handler(event_data)
                logger.info(f"✅ Handler ejecutado exitosamente: {event_type}")
            else:
                logger.warning(f"No hay handler para evento: {event_type}")

        except Exception as e:
            logger.error(f"Error procesando evento {event_data.get('event_type')}: {e}")


async def create_event_consumer(kafka_client: KafkaClient) -> OrderEventConsumer:
    """Factory para crear el consumidor de eventos"""
    consumer = OrderEventConsumer(kafka_client)
    await consumer.setup()
    return consumer
