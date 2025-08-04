import logging
from datetime import datetime
from typing import Any

from motor.motor_asyncio import AsyncIOMotorDatabase
from shared.events import EventFactory, EventType
from shared.kafka_client import KafkaClient

from src.domain.entities import Product, ProductFactory, StockReservation
from src.domain.value_objects import Quantity, ReservationStatus
from src.infrastructure.repositories import (
    ProductRepository,
    StockReservationRepository,
)

logger = logging.getLogger(__name__)


class InventoryApplicationService:
    """Servicio de aplicación para la gestión de inventario"""

    def __init__(self, db: AsyncIOMotorDatabase, kafka_client: KafkaClient):
        self.db = db
        self.kafka_client = kafka_client
        self.product_repo = ProductRepository(db)
        self.reservation_repo = StockReservationRepository(db)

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

    async def get_all_products(self, skip: int = 0, limit: int = 100) -> list[Product]:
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

    async def get_low_stock_products(self) -> list[Product]:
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

            for item in items:
                product_id = item.get("product_id")
                quantity = item.get("quantity", 0)

                if not product_id or quantity <= 0:
                    failed_items.append(item)
                    continue

                # Verificar disponibilidad (buscar por SKU ya que product_id es el SKU)
                product = await self.product_repo.get_by_sku(product_id)
                quantity_vo = Quantity(quantity)
                if not product or not product.can_reserve(quantity_vo):
                    failed_items.append(item)
                    continue

                # Crear reserva usando el factory (usar el ID real del producto)
                reservation = ProductFactory.create_stock_reservation(
                    order_id=order_id,
                    product_id=product.id.value,  # Usar el ID real del producto
                    quantity=quantity,
                    expires_in_minutes=30,
                )

                # Intentar reservar stock (usar el ID real del producto)
                quantity_vo = Quantity(quantity)
                if await self.product_repo.reserve_stock(product.id.value, quantity):
                    created_reservation = await self.reservation_repo.create(
                        reservation
                    )
                    reservations.append(created_reservation)
                else:
                    failed_items.append(item)

            # Si hay items fallidos, liberar las reservas exitosas
            if failed_items:
                for reservation in reservations:
                    logger.info(
                        f"Liberando reservar inventario product_id {reservation.product_id.value}."
                        f" Cantidad: {reservation.quantity.value}"
                    )
                    await self.product_repo.release_stock(
                        reservation.product_id.value, reservation.quantity.value
                    )
                    await self.reservation_repo.delete(reservation.id)

                logger.warning(
                    f"Fallo al reservar inventario para orden {order_id}. Items fallidos: {len(failed_items)}"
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
            logger.info(f"reservation: {len(reservations)}")
            for reservation in reservations:
                if reservation.status == ReservationStatus.PENDING:
                    # Liberar stock (usar el valor del ProductId)
                    await self.product_repo.release_stock(
                        reservation.product_id.value, reservation.quantity.value
                    )

                    # Marcar reserva como cancelada
                    reservation.cancel()
                    await self.reservation_repo.update(reservation)

            # Publicar evento de inventario liberado
            await self._publish_inventory_released_event(order_id, reservations, reason)

            logger.info(f"Inventario liberado para orden {order_id}: {reason}")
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

    async def _publish_inventory_reserved_event(
        self, order_id: str, reservations: list[StockReservation]
    ):
        """Publica evento de inventario reservado"""
        try:
            for reservation in reservations:
                event_data = {
                    "order_id": order_id,
                    "product_id": reservation.product_id,
                    "quantity": reservation.quantity,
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
            for reservation in reservations:
                event_data = {
                    "order_id": order_id,
                    "product_id": reservation.product_id,
                    "quantity": reservation.quantity,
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
