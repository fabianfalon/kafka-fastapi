import logging
from datetime import datetime
from typing import Any, List

from motor.motor_asyncio import AsyncIOMotorDatabase
from shared.events import EventFactory, EventType
from shared.kafka_client import KafkaClient

from src.domain.entities import Product, ProductFactory, StockReservation
from src.domain.repositories import ProductRepository, StockReservationRepository
from src.domain.value_objects import Quantity, ReservationStatus
from src.infrastructure.dependencies import (
    get_product_repository_with_db,
    get_stock_reservation_repository_with_db,
)

logger = logging.getLogger(__name__)


class InventoryApplicationService:
    """Servicio de aplicación para la gestión de inventario"""

    def __init__(self, db: AsyncIOMotorDatabase, kafka_client: KafkaClient):
        self.db = db
        self.kafka_client = kafka_client
        self.product_repo: ProductRepository = get_product_repository_with_db(db)
        self.reservation_repo: StockReservationRepository = (
            get_stock_reservation_repository_with_db(db)
        )

    async def create_product(self, product_data: dict[str, Any]) -> Product:
        """Crea un nuevo producto"""
        try:
            # Crear producto usando el factory
            product = ProductFactory.create_product(
                name=product_data["name"],
                sku=product_data["sku"],
                price=product_data["price"],
                stock_quantity=product_data["stock_quantity"],
                description=product_data.get("description"),
                currency=product_data.get("currency", "USD"),
            )

            # Si hay status en los datos, actualizarlo
            if "status" in product_data:
                product.status = product_data["status"]

            created_product = await self.product_repo.create(product)
            logger.info(f"Producto creado: {created_product.id.value}")
            return created_product
        except Exception as e:
            logger.error(f"Error creando producto: {e}")
            raise

    async def get_product(self, product_id: str) -> Product | None:
        """Obtiene un producto por ID"""
        try:
            return await self.product_repo.get_by_id(product_id)
        except Exception as e:
            logger.error(f"Error obteniendo producto {product_id}: {e}")
            raise

    async def get_product_by_sku(self, sku: str) -> Product | None:
        """Obtiene un producto por SKU"""
        try:
            return await self.product_repo.get_by_sku(sku)
        except Exception as e:
            logger.error(f"Error obteniendo producto por SKU {sku}: {e}")
            raise

    async def get_all_products(self, skip: int = 0, limit: int = 100) -> List[Product]:
        """Obtiene todos los productos"""
        try:
            return await self.product_repo.get_all(skip, limit)
        except Exception as e:
            logger.error(f"Error obteniendo productos: {e}")
            raise

    async def update_product(
        self, product_id: str, product_data: dict[str, Any]
    ) -> Product | None:
        """Actualiza un producto"""
        try:
            existing_product = await self.product_repo.get_by_id(product_id)
            if not existing_product:
                return None

            # Actualizar solo los campos proporcionados
            for key, value in product_data.items():
                if hasattr(existing_product, key):
                    setattr(existing_product, key, value)

            existing_product.updated_at = datetime.utcnow()
            updated_product = await self.product_repo.update(existing_product)

            logger.info(f"Producto actualizado: {product_id}")
            return updated_product

        except Exception as e:
            logger.error(f"Error actualizando producto {product_id}: {e}")
            raise

    async def delete_product(self, product_id: str) -> bool:
        """Elimina un producto"""
        try:
            return await self.product_repo.delete(product_id)
        except Exception as e:
            logger.error(f"Error eliminando producto {product_id}: {e}")
            raise

    async def add_stock(self, product_id: str, quantity: int) -> Product | None:
        """Agrega stock a un producto"""
        try:
            product = await self.product_repo.get_by_id(product_id)
            if not product:
                return None

            quantity_vo = Quantity(quantity)
            product.add_stock(quantity_vo)
            updated_product = await self.product_repo.update(product)

            logger.info(f"Stock agregado al producto {product_id}: {quantity} unidades")
            return updated_product

        except Exception as e:
            logger.error(f"Error agregando stock al producto {product_id}: {e}")
            raise

    async def get_low_stock_products(self) -> List[Product]:
        """Obtiene productos con stock bajo"""
        try:
            return await self.product_repo.get_low_stock_products()
        except Exception as e:
            logger.error(f"Error obteniendo productos con stock bajo: {e}")
            raise

    async def reserve_inventory_for_order(
        self, order_id: str, items: list[dict[str, Any]]
    ) -> bool:
        """Reserva inventario para una orden"""
        try:
            reservations = []
            failed_items = []
            validation_errors = []

            for item in items:
                product_id = item.get("product_id")
                quantity = item.get("quantity", 0)

                if not product_id or quantity <= 0:
                    failed_items.append(item)
                    validation_errors.append(
                        f"Producto {product_id}: cantidad inválida ({quantity})"
                    )
                    continue

                product = await self.product_repo.get_by_id(product_id)
                if not product:
                    failed_items.append(item)
                    validation_errors.append(f"Producto {product_id}: no existe")
                    continue

                quantity_vo = Quantity(quantity)
                if not product.can_reserve(quantity_vo):
                    failed_items.append(item)
                    available_stock = (
                        product.stock_quantity.value - product.reserved_quantity.value
                    )
                    validation_errors.append(
                        f"Producto {product_id}: stock insuficiente "
                        f"(solicitado: {quantity}, disponible: {available_stock})"
                    )
                    continue

                reservation = ProductFactory.create_stock_reservation(
                    order_id=order_id,
                    product_id=product.id.value,
                    quantity=quantity,
                    expires_in_minutes=30,
                )

                if await self.product_repo.reserve_stock(product.id.value, quantity):
                    created_reservation = await self.reservation_repo.create(
                        reservation
                    )
                    reservations.append(created_reservation)
                    logger.info(
                        f"Stock reservado para producto {product_id}: {quantity} unidades"
                    )
                else:
                    failed_items.append(item)
                    validation_errors.append(
                        f"Producto {product_id}: error al reservar stock"
                    )

            # Si hay items fallidos, liberar las reservas exitosas y cancelar la orden
            if failed_items:
                # Liberar reservas exitosas
                for reservation in reservations:
                    logger.info(
                        f"Liberando reserva de inventario product_id {reservation.product_id.value}. "
                        f"Cantidad: {reservation.quantity.value}"
                    )
                    await self.product_repo.release_stock(
                        reservation.product_id.value, reservation.quantity.value
                    )
                    await self.reservation_repo.delete(reservation.id.value)

                # Publicar evento de cancelación automática
                await self._publish_order_cancelled_event(order_id, validation_errors)

                logger.warning(
                    f"Fallo al reservar inventario para orden {order_id}. "
                    f"Items fallidos: {len(failed_items)}. Errores: {validation_errors}"
                )
                return False

            # Publicar evento de inventario reservado
            await self._publish_inventory_reserved_event(order_id, reservations)
            logger.info(f"Inventario reservado exitosamente para orden {order_id}")
            return True
        except Exception as e:
            logger.error(f"Error reservando inventario para orden {order_id}: {e}")
            raise

    async def release_inventory_for_order(self, order_id: str, reason: str) -> bool:
        """Libera inventario reservado para una orden"""
        try:
            reservations = await self.reservation_repo.get_by_order_id(order_id)
            logger.info(
                f"Reservas encontradas para orden {order_id}: {len(reservations)}"
            )

            stock_released_count = 0
            processed_reservations = []

            for reservation in reservations:
                if reservation.status == ReservationStatus.PENDING:
                    # Liberar stock
                    await self.product_repo.release_stock(
                        reservation.product_id.value, reservation.quantity.value
                    )
                    # Marcar reserva como cancelada
                    reservation.cancel()
                    await self.reservation_repo.update(reservation)

                    stock_released_count += 1
                    processed_reservations.append(reservation)
                    logger.info(
                        f"Stock liberado para producto {reservation.product_id.value}: {reservation.quantity.value} unidades"
                    )
                else:
                    logger.info(
                        f"Reserva {reservation.id.value} ya procesada con estado: {reservation.status}"
                    )

            # Solo publicar evento si realmente se liberó stock
            if stock_released_count > 0:
                await self._publish_inventory_released_event(
                    order_id, processed_reservations, reason
                )
                logger.info(
                    f"Inventario liberado para orden {order_id}: {stock_released_count} productos liberados - {reason}"
                )
            else:
                logger.info(
                    f"No se liberó stock para orden {order_id} - todas las reservas ya procesadas"
                )

            return True

        except Exception as e:
            logger.error(f"Error liberando inventario para orden {order_id}: {e}")
            raise

    async def confirm_inventory_for_order(self, order_id: str, payment_id: str) -> bool:
        """Confirma el inventario reservado para una orden pagada"""
        try:
            reservations = await self.reservation_repo.get_by_order_id(order_id)

            for reservation in reservations:
                if reservation.status == ReservationStatus.PENDING:
                    # Consumir stock (reservado y disponible)
                    await self.product_repo.consume_stock(
                        reservation.product_id.value, reservation.quantity.value
                    )
                    # Confirmar reserva
                    reservation.confirm()
                    await self.reservation_repo.update(reservation)

            logger.info(f"Inventario confirmado para orden {order_id}")
            return True

        except Exception as e:
            logger.error(f"Error confirmando inventario para orden {order_id}: {e}")
            raise

    async def process_expired_reservations(self) -> int:
        """Procesa reservas expiradas"""
        try:
            expired_reservations = (
                await self.reservation_repo.get_expired_reservations()
            )
            processed_count = 0

            for reservation in expired_reservations:
                # Liberar stock
                await self.product_repo.release_stock(
                    reservation.product_id.value, reservation.quantity.value
                )
                # Marcar como expirada
                reservation.mark_as_expired()
                await self.reservation_repo.update(reservation)
                processed_count += 1

            if processed_count > 0:
                logger.info(f"Procesadas {processed_count} reservas expiradas")

            return processed_count

        except Exception as e:
            logger.error(f"Error procesando reservas expiradas: {e}")
            raise

    async def _publish_order_cancelled_event(
        self, order_id: str, validation_errors: list[str]
    ) -> None:
        """Publica evento de orden cancelada automáticamente por falta de inventario"""
        try:
            event_data = {
                "order_id": order_id,
                "reason": "Falta de inventario",
                "validation_errors": validation_errors,
                "cancelled_by": "inventory-service",
                "cancelled_at": datetime.utcnow().isoformat(),
            }

            event = EventFactory.create_event(
                EventType.ORDER_CANCELLED,
                event_data,
                "inventory-service",
                order_id,
            )

            await self.kafka_client.publish_event_async(event)
            logger.info(
                f"Evento ORDER_CANCELLED publicado para orden {order_id} por falta de inventario"
            )

        except Exception as e:
            logger.error(f"Error publicando evento de orden cancelada: {e}")

    async def _publish_inventory_reserved_event(
        self, order_id: str, reservations: list[StockReservation]
    ):
        """Publica evento de inventario reservado"""
        try:
            for reservation in reservations:
                event_data = {
                    "order_id": order_id,
                    "product_id": reservation.product_id.value,
                    "quantity": reservation.quantity.value,
                    "reserved_until": reservation.expires_at.isoformat(),
                }

                event = EventFactory.create_event(
                    EventType.INVENTORY_RESERVED,
                    event_data,
                    "inventory-service",
                    order_id,
                )

                await self.kafka_client.publish_event_async(event)

        except Exception as e:
            logger.error(f"Error publicando evento de inventario reservado: {e}")

    async def _publish_inventory_released_event(
        self, order_id: str, reservations: list[StockReservation], reason: str
    ):
        """Publica evento de inventario liberado"""
        try:
            released_items = []
            for reservation in reservations:
                event_data = {
                    "order_id": order_id,
                    "released_items": released_items,
                    "total_items_released": len(released_items),
                    "product_id": reservation.product_id.value,
                    "quantity": reservation.quantity.value,
                    "reason": reason,
                }

                event = EventFactory.create_event(
                    EventType.INVENTORY_RELEASED,
                    event_data,
                    "inventory-service",
                    order_id,
                )

                await self.kafka_client.publish_event_async(event)

        except Exception as e:
            logger.error(f"Error publicando evento de inventario liberado: {e}")
