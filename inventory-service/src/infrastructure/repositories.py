import logging
from datetime import datetime

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

from src.domain.entities import (
    Product,
    ProductStatus,
    StockReservation,
)
from src.domain.value_objects import SKU, Money, ProductId, Quantity
from src.infrastructure.database import (
    get_products_collection,
    get_stock_reservations_collection,
)

logger = logging.getLogger(__name__)


class ProductRepository:
    """Repositorio para la gestión de productos"""

    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self.collection = get_products_collection()

    def _document_to_product(self, doc: dict) -> Product:
        """Convierte un documento de MongoDB a entidad Product"""

        # Crear value objects
        product_id = ProductId(str(doc["_id"]))
        sku = SKU(doc["sku"])
        price = Money(doc["price"], doc.get("currency", "USD"))
        stock_quantity = Quantity(doc["stock_quantity"])
        reserved_quantity = Quantity(doc["reserved_quantity"])

        # Crear producto directamente con los datos del documento
        product = Product(
            id=product_id,
            name=doc["name"],
            sku=sku,
            price=price,
            stock_quantity=stock_quantity,
            description=doc.get("description"),
            reserved_quantity=reserved_quantity,
            status=ProductStatus(doc["status"]),
            created_at=doc["created_at"],
            updated_at=doc["updated_at"],
        )

        return product

    async def create(self, product: Product) -> Product:
        """Crea un nuevo producto"""
        try:
            # Convertir entidad a diccionario para MongoDB
            product_dict = {
                "name": product.name,
                "sku": product.sku.value,
                "price": product.price.amount,
                "currency": product.price.currency,
                "stock_quantity": product.stock_quantity.value,
                "reserved_quantity": product.reserved_quantity.value,
                "description": product.description,
                "status": product.status.value,
                "created_at": product.created_at,
                "updated_at": product.updated_at,
            }

            # Generar un nuevo ObjectId para MongoDB
            mongo_id = ObjectId()
            product_dict["_id"] = mongo_id
            product_dict["id"] = str(mongo_id)

            await self.collection.insert_one(product_dict)
            logger.info(f"Producto creado: {product_dict['id']}")

            # Crear un nuevo producto con el ID generado
            from src.domain.value_objects import ProductId

            new_product = Product(
                id=ProductId(product_dict["id"]),
                name=product.name,
                sku=product.sku,
                price=product.price,
                stock_quantity=product.stock_quantity,
                description=product.description,
                reserved_quantity=product.reserved_quantity,
                status=product.status,
                created_at=product.created_at,
                updated_at=product.updated_at,
            )
            return new_product

        except Exception as e:
            logger.error(f"Error creando producto: {e}")
            raise

    async def get_by_id(self, product_id: str) -> Product | None:
        """Obtiene un producto por ID"""
        try:
            doc = await self.collection.find_one({"_id": ObjectId(product_id)})
            if doc:
                return self._document_to_product(doc)
            return None

        except Exception as e:
            logger.error(f"Error obteniendo producto {product_id}: {e}")
            raise

    async def get_by_sku(self, sku: str) -> Product | None:
        """Obtiene un producto por SKU"""
        try:
            doc = await self.collection.find_one({"sku": sku})
            if doc:
                return self._document_to_product(doc)
            return None

        except Exception as e:
            logger.error(f"Error obteniendo producto por SKU {sku}: {e}")
            raise

    async def get_all(self, skip: int = 0, limit: int = 100) -> list[Product]:
        """Obtiene todos los productos"""
        try:
            cursor = self.collection.find().skip(skip).limit(limit)
            products = []
            async for doc in cursor:
                products.append(self._document_to_product(doc))
            return products

        except Exception as e:
            logger.error(f"Error obteniendo productos: {e}")
            raise

    async def get_low_stock_products(self) -> list[Product]:
        """Obtiene productos con stock bajo"""
        try:
            cursor = self.collection.find(
                {
                    "$expr": {
                        "$lte": [
                            {"$subtract": ["$stock_quantity", "$reserved_quantity"]},
                            10,
                        ]
                    }
                }
            )
            products = []
            async for doc in cursor:
                products.append(self._document_to_product(doc))
            return products

        except Exception as e:
            logger.error(f"Error obteniendo productos con stock bajo: {e}")
            raise

    async def update(self, product: Product) -> Product:
        """Actualiza un producto"""
        try:
            product_dict = {
                "name": product.name,
                "sku": product.sku.value,
                "price": product.price.amount,
                "currency": product.price.currency,
                "stock_quantity": product.stock_quantity.value,
                "reserved_quantity": product.reserved_quantity.value,
                "description": product.description,
                "status": product.status.value,
                "updated_at": datetime.utcnow(),
            }

            await self.collection.update_one(
                {"_id": ObjectId(product.id.value)}, {"$set": product_dict}
            )
            logger.info(f"Producto actualizado: {product.id.value}")
            return product

        except Exception as e:
            logger.error(f"Error actualizando producto {product.id.value}: {e}")
            raise

    async def delete(self, product_id: str) -> bool:
        """Elimina un producto"""
        try:
            result = await self.collection.delete_one({"_id": ObjectId(product_id)})
            deleted = result.deleted_count > 0
            if deleted:
                logger.info(f"Producto eliminado: {product_id}")
            return deleted

        except Exception as e:
            logger.error(f"Error eliminando producto {product_id}: {e}")
            raise

    async def reserve_stock(self, product_id: str, quantity: int) -> bool:
        """Reserva stock de un producto"""
        try:
            result = await self.collection.update_one(
                {
                    "_id": ObjectId(product_id),
                    "$expr": {
                        "$gte": [
                            {"$subtract": ["$stock_quantity", "$reserved_quantity"]},
                            quantity,
                        ]
                    },
                },
                {
                    "$inc": {"reserved_quantity": quantity},
                    "$set": {"updated_at": datetime.utcnow()},
                },
            )

            success = result.modified_count > 0
            if success:
                logger.info(
                    f"Stock reservado para producto {product_id}: {quantity} unidades"
                )
            else:
                logger.warning(
                    f"No se pudo reservar stock para producto {product_id}: cantidad insuficiente"
                )

            return success

        except Exception as e:
            logger.error(f"Error reservando stock para producto {product_id}: {e}")
            raise

    async def release_stock(self, product_id: str, quantity: int) -> bool:
        """Libera stock reservado de un producto"""
        try:
            result = await self.collection.update_one(
                {"_id": ObjectId(product_id), "reserved_quantity": {"$gte": quantity}},
                {
                    "$inc": {"reserved_quantity": -quantity},
                    "$set": {"updated_at": datetime.utcnow()},
                },
            )

            success = result.modified_count > 0
            if success:
                logger.info(
                    f"Stock liberado para producto {product_id}: {quantity} unidades"
                )
            else:
                logger.warning(
                    f"No se pudo liberar stock para producto {product_id}: cantidad insuficiente"
                )

            return success

        except Exception as e:
            logger.error(f"Error liberando stock para producto {product_id}: {e}")
            raise

    async def consume_stock(self, product_id: str, quantity: int) -> bool:
        """Consume stock de un producto (reservado y disponible)"""
        try:
            result = await self.collection.update_one(
                {"_id": ObjectId(product_id), "reserved_quantity": {"$gte": quantity}},
                {
                    "$inc": {
                        "reserved_quantity": -quantity,
                        "stock_quantity": -quantity,
                    },
                    "$set": {"updated_at": datetime.utcnow()},
                },
            )

            success = result.modified_count > 0
            if success:
                logger.info(
                    f"Stock consumido para producto {product_id}: {quantity} unidades"
                )
            else:
                logger.warning(
                    f"No se pudo consumir stock para producto {product_id}: cantidad insuficiente"
                )

            return success

        except Exception as e:
            logger.error(f"Error consumiendo stock para producto {product_id}: {e}")
            raise


class StockReservationRepository:
    """Repositorio para la gestión de reservas de stock"""

    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self.collection = get_stock_reservations_collection()

    def _document_to_reservation(self, doc: dict) -> StockReservation:
        """Convierte un documento de MongoDB a entidad StockReservation"""
        from src.domain.value_objects import (
            OrderId,
            ProductId,
            Quantity,
            ReservationId,
            ReservationStatus,
        )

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

            # Actualizar la reserva con el nuevo ID
            from src.domain.value_objects import ReservationId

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

    async def get_by_order_id(self, order_id: str) -> list[StockReservation]:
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

    async def get_expired_reservations(self) -> list[StockReservation]:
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
