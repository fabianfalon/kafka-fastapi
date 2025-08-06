import logging
from datetime import datetime
from typing import List

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

from src.domain.entities import StockReservation
from src.domain.repositories import StockReservationRepository
from src.domain.value_objects import (
    OrderId,
    ProductId,
    Quantity,
    ReservationId,
    ReservationStatus,
)
from src.infrastructure.database import get_stock_reservations_collection

logger = logging.getLogger(__name__)


class MongoStockReservationRepository(StockReservationRepository):
    """Implementación MongoDB del repositorio de reservas de stock"""

    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self.collection = get_stock_reservations_collection()

    def _document_to_reservation(self, doc: dict) -> StockReservation:
        """Convierte un documento de MongoDB a entidad StockReservation"""

        return StockReservation(
            id=ReservationId(str(doc["_id"])),
            order_id=OrderId(doc["order_id"]),
            product_id=ProductId(doc["product_id"]),
            quantity=Quantity(doc["quantity"]),
            status=ReservationStatus(doc["status"]),
            expires_at=doc["expires_at"],
            created_at=doc["created_at"],
            updated_at=doc["updated_at"],
        )

    async def create(self, reservation: StockReservation) -> StockReservation:
        """Crea una nueva reserva de stock"""
        try:
            reservation_dict = {
                "order_id": reservation.order_id.value,
                "product_id": reservation.product_id.value,
                "quantity": reservation.quantity.value,
                "status": reservation.status.value,
                "expires_at": reservation.expires_at,
                "created_at": reservation.created_at,
                "updated_at": reservation.updated_at,
            }

            # Generar un nuevo ObjectId para MongoDB
            mongo_id = ObjectId()
            reservation_dict["_id"] = mongo_id
            reservation_dict["id"] = str(mongo_id)

            await self.collection.insert_one(reservation_dict)
            logger.info(f"Reserva creada: {reservation_dict['id']}")

            reservation.id = ReservationId(reservation_dict["id"])
            return reservation

        except Exception as e:
            logger.error(f"Error creando reserva: {e}")
            raise

    async def get_by_id(self, reservation_id: str) -> StockReservation | None:
        """Obtiene una reserva por ID"""
        try:
            doc = await self.collection.find_one({"_id": ObjectId(reservation_id)})
            if doc:
                return self._document_to_reservation(doc)
            return None

        except Exception as e:
            logger.error(f"Error obteniendo reserva {reservation_id}: {e}")
            raise

    async def get_by_order_id(self, order_id: str) -> List[StockReservation]:
        """Obtiene reservas por ID de orden"""
        try:
            cursor = self.collection.find({"order_id": order_id})
            reservations = []
            async for doc in cursor:
                reservations.append(self._document_to_reservation(doc))
            return reservations

        except Exception as e:
            logger.error(f"Error obteniendo reservas para orden {order_id}: {e}")
            raise

    async def get_expired_reservations(self) -> List[StockReservation]:
        """Obtiene reservas expiradas"""
        try:
            cursor = self.collection.find(
                {"expires_at": {"$lt": datetime.utcnow()}, "status": "pending"}
            )
            reservations = []
            async for doc in cursor:
                reservations.append(self._document_to_reservation(doc))
            return reservations

        except Exception as e:
            logger.error(f"Error obteniendo reservas expiradas: {e}")
            raise

    async def update(self, reservation: StockReservation) -> StockReservation:
        """Actualiza una reserva"""
        try:
            reservation_dict = {
                "order_id": reservation.order_id.value,
                "product_id": reservation.product_id.value,
                "quantity": reservation.quantity.value,
                "status": reservation.status.value,
                "expires_at": reservation.expires_at,
                "updated_at": datetime.utcnow(),
            }

            await self.collection.update_one(
                {"_id": ObjectId(reservation.id.value)}, {"$set": reservation_dict}
            )
            logger.info(f"Reserva actualizada: {reservation.id.value}")
            return reservation

        except Exception as e:
            logger.error(f"Error actualizando reserva {reservation.id.value}: {e}")
            raise

    async def delete(self, reservation_id: str) -> bool:
        """Elimina una reserva"""
        try:
            result = await self.collection.delete_one({"_id": ObjectId(reservation_id)})
            deleted = result.deleted_count > 0
            if deleted:
                logger.info(f"Reserva eliminada: {reservation_id}")
            return deleted

        except Exception as e:
            logger.error(f"Error eliminando reserva {reservation_id}: {e}")
            raise

    async def delete_by_order_id(self, order_id: str) -> bool:
        """Elimina todas las reservas de una orden"""
        try:
            result = await self.collection.delete_many({"order_id": order_id})
            deleted = result.deleted_count > 0
            if deleted:
                logger.info(
                    f"Reservas eliminadas para orden {order_id}: {result.deleted_count}"
                )
            return deleted

        except Exception as e:
            logger.error(f"Error eliminando reservas para orden {order_id}: {e}")
            raise
