from ..domain.entities import Product, StockReservation
from ..domain.value_objects import ProductStatus
from .dto import (
    AddStockResponseDTO,
    HealthResponseDTO,
    ProcessExpiredReservationsResponseDTO,
    ProductCreateDTO,
    ProductResponseDTO,
    ProductUpdateDTO,
    StockReservationResponseDTO,
)


class ProductMapper:
    """Mapper para convertir entre entidades Product y DTOs"""

    @staticmethod
    def to_response_dto(product: Product) -> ProductResponseDTO:
        """Convierte una entidad Product a ProductResponseDTO"""
        return ProductResponseDTO(
            id=product.id.value,
            name=product.name,
            description=product.description,
            sku=product.sku.value,
            price=product.price.amount,
            stock_quantity=product.stock_quantity.value,
            reserved_quantity=product.reserved_quantity.value,
            available_quantity=product.available_quantity.value,
            status=product.status.value,
            is_low_stock=product.is_low_stock,
            is_out_of_stock=product.is_out_of_stock,
            created_at=product.created_at.isoformat() if product.created_at else None,
            updated_at=product.updated_at.isoformat() if product.updated_at else None,
        )

    @staticmethod
    def from_create_dto(dto: ProductCreateDTO) -> dict:
        """Convierte ProductCreateDTO a diccionario para crear entidad"""
        return {
            "name": dto.name,
            "sku": dto.sku,
            "price": dto.price,
            "stock_quantity": dto.stock_quantity,
            "description": dto.description,
            "status": ProductStatus(dto.status.value),
        }

    @staticmethod
    def from_update_dto(dto: ProductUpdateDTO) -> dict:
        """Convierte ProductUpdateDTO a diccionario para actualizar entidad"""
        update_data = {}

        if dto.name is not None:
            update_data["name"] = dto.name
        if dto.description is not None:
            update_data["description"] = dto.description
        if dto.sku is not None:
            update_data["sku"] = dto.sku
        if dto.price is not None:
            update_data["price"] = dto.price
        if dto.stock_quantity is not None:
            update_data["stock_quantity"] = dto.stock_quantity
        if dto.status is not None:
            update_data["status"] = ProductStatus(dto.status.value)

        return update_data


class StockReservationMapper:
    """Mapper para convertir entre entidades StockReservation y DTOs"""

    @staticmethod
    def to_response_dto(reservation: StockReservation) -> StockReservationResponseDTO:
        """Convierte una entidad StockReservation a StockReservationResponseDTO"""
        return StockReservationResponseDTO(
            id=reservation.id.value,
            order_id=reservation.order_id.value,
            product_id=reservation.product_id.value,
            quantity=reservation.quantity.value,
            status=reservation.status.value,
            expires_at=reservation.expires_at.isoformat()
            if reservation.expires_at
            else None,
            is_expired=reservation.is_expired,
            created_at=reservation.created_at.isoformat()
            if reservation.created_at
            else None,
            updated_at=reservation.updated_at.isoformat()
            if reservation.updated_at
            else None,
        )


class ResponseMapper:
    """Mapper para respuestas específicas"""

    @staticmethod
    def to_add_stock_response(
        product_id: str, quantity_added: int, new_stock: int
    ) -> AddStockResponseDTO:
        """Crea respuesta para agregar stock"""
        return AddStockResponseDTO(
            message="Stock agregado exitosamente",
            product_id=product_id,
            quantity_added=quantity_added,
            new_stock=new_stock,
        )

    @staticmethod
    def to_process_expired_reservations_response(
        processed_count: int,
    ) -> ProcessExpiredReservationsResponseDTO:
        """Crea respuesta para procesar reservas expiradas"""
        return ProcessExpiredReservationsResponseDTO(
            message=f"Procesadas {processed_count} reservas expiradas",
            processed_count=processed_count,
        )

    @staticmethod
    def to_health_response(
        service_name: str, kafka_connected: bool
    ) -> HealthResponseDTO:
        """Crea respuesta de health check"""
        return HealthResponseDTO(
            status="healthy", service=service_name, kafka_connected=kafka_connected
        )
