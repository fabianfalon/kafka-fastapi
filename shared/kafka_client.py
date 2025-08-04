import asyncio
import json
import logging
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

from kafka import KafkaConsumer, KafkaProducer
from kafka.errors import KafkaError

from shared.config import Settings
from shared.events import BaseEvent, EventType

logger = logging.getLogger(__name__)


class KafkaClient:
    def __init__(self, settings: Settings, service_name: str):
        self.settings = settings
        self.service_name = service_name
        self.producer = None
        self.consumer = None
        self._executor = ThreadPoolExecutor(max_workers=4)

    def _get_producer(self) -> KafkaProducer:
        if self.producer is None:
            self.producer = KafkaProducer(
                bootstrap_servers=self.settings.KAFKA_BOOTSTRAP_SERVERS,
                value_serializer=lambda v: json.dumps(v, default=str).encode("utf-8"),
                key_serializer=lambda k: k.encode("utf-8") if k else None,
                retries=3,
                acks="all",
            )
        return self.producer

    def _get_consumer(self, topics: list, group_id: str = None) -> KafkaConsumer:
        if self.consumer is None:
            self.consumer = KafkaConsumer(
                *topics,
                bootstrap_servers=self.settings.KAFKA_BOOTSTRAP_SERVERS,
                group_id=group_id
                or f"{self.service_name}-{self.settings.KAFKA_GROUP_ID}",
                auto_offset_reset="earliest",
                enable_auto_commit=True,
                value_deserializer=lambda x: json.loads(x.decode("utf-8"))
                if x
                else None,
                key_deserializer=lambda x: x.decode("utf-8") if x else None,
            )
        return self.consumer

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

    def publish_event(self, event: BaseEvent, topic: str = None) -> bool:
        """Publica un evento en Kafka"""
        try:
            producer = self._get_producer()
            topic = topic or event.event_type.value

            # Convertir el evento a diccionario y manejar datetime
            event_dict = event.model_dump()
            event_dict = self._serialize_datetime_fields(event_dict)

            # Publicar con correlation_id como key para ordenamiento
            future = producer.send(topic, key=event.correlation_id, value=event_dict)

            # Esperar confirmación
            record_metadata = future.get(timeout=10)
            logger.info(
                f"Evento publicado en {record_metadata.topic} partición {record_metadata.partition} offset {record_metadata.offset}"
            )
            return True

        except KafkaError as e:
            logger.error(f"Error publicando evento en Kafka: {e}")
            return False
        except Exception as e:
            logger.error(f"Error inesperado publicando evento: {e}")
            return False

    def publish_event_async(self, event: BaseEvent, topic: str = None):
        """Publica un evento de forma asíncrona"""
        loop = asyncio.get_event_loop()
        return loop.run_in_executor(self._executor, self.publish_event, event, topic)

    def consume_events(self, topics: list, handler: Callable, group_id: str = None):
        """Consume eventos de Kafka de forma síncrona"""
        consumer = self._get_consumer(topics, group_id)

        try:
            for message in consumer:
                try:
                    # Parsear el evento
                    event_data = message.value
                    event_type = EventType(event_data.get("event_type"))

                    logger.info(
                        f"Evento recibido: {event_type} de {event_data.get('source_service')}"
                    )

                    # Ejecutar el handler
                    handler(event_data)

                except Exception as e:
                    logger.error(f"Error procesando mensaje: {e}")
                    continue

        except KeyboardInterrupt:
            logger.info("Deteniendo consumo de eventos...")
        finally:
            consumer.close()

    async def consume_events_async(
        self, topics: list, handler: Callable, group_id: str = None
    ):
        """Consume eventos de Kafka de forma asíncrona"""
        loop = asyncio.get_event_loop()

        def consume_sync():
            consumer = self._get_consumer(topics, group_id)

            try:
                for message in consumer:
                    try:
                        event_data = message.value
                        event_type = EventType(event_data.get("event_type"))

                        logger.info(
                            f"Evento recibido: {event_type} de {event_data.get('source_service')}"
                        )

                        # Ejecutar el handler de forma asíncrona en el event loop principal
                        future = asyncio.run_coroutine_threadsafe(
                            handler(event_data), loop
                        )

                        # Manejar errores de la coroutine de forma no bloqueante
                        def handle_future_done(fut):
                            try:
                                fut.result()
                            except Exception as e:
                                logger.error(f"Error en handler asíncrono: {e}")

                        future.add_done_callback(handle_future_done)

                    except Exception as e:
                        logger.error(f"Error procesando mensaje: {e}")
                        continue

            except KeyboardInterrupt:
                logger.info("Deteniendo consumo de eventos...")
            finally:
                consumer.close()

        await loop.run_in_executor(self._executor, consume_sync)

    def close(self):
        """Cierra las conexiones de Kafka"""
        if self.producer:
            self.producer.close()
        if self.consumer:
            self.consumer.close()
        self._executor.shutdown(wait=True)


class SagaOrchestrator:
    """Orquestador para el patrón Saga"""

    def __init__(self, kafka_client: KafkaClient):
        self.kafka_client = kafka_client
        self.compensation_actions = {}

    def register_compensation(self, event_type: str, compensation_action: Callable):
        """Registra una acción de compensación para un tipo de evento"""
        self.compensation_actions[event_type] = compensation_action

    async def execute_saga_step(
        self,
        event: BaseEvent,
        step_action: Callable,
        compensation_action: Callable = None,
    ):
        """Ejecuta un paso de la saga con compensación automática"""
        try:
            # Ejecutar la acción
            result = await step_action(event)

            # Registrar compensación si se proporciona
            if compensation_action:
                self.register_compensation(event.event_type.value, compensation_action)

            return result

        except Exception as e:
            logger.error(f"Error en paso de saga: {e}")

            # Ejecutar compensación si está disponible
            if event.event_type.value in self.compensation_actions:
                try:
                    await self.compensation_actions[event.event_type.value](event)
                    logger.info(f"Compensación ejecutada para {event.event_type.value}")
                except Exception as comp_error:
                    logger.error(f"Error en compensación: {comp_error}")

            raise e

    async def compensate_all(self, correlation_id: str):
        """Ejecuta todas las compensaciones para una correlación específica"""
        # Esta implementación requeriría un store de eventos para rastrear
        # todos los eventos de una saga específica
        pass
