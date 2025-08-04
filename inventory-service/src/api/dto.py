from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field, validator


class ProductStatusDTO(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    DISCONTINUED = "discontinued"


class ReservationStatusDTO(str, Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    EXPIRED = "expired"
    CANCELLED = "cancelled"


class ProductCreateDTO(BaseModel):
    """DTO para crear un producto"""

    name: str = Field(
        ..., min_length=1, max_length=200, description="Nombre del producto"
    )
    description: str | None = Field(
        None, max_length=1000, description="Descripción del producto"
    )
    sku: str = Field(..., min_length=3, max_length=50, description="SKU del producto")
    price: float = Field(..., gt=0, description="Precio del producto")
    stock_quantity: int = Field(..., ge=0, description="Cantidad en stock")
    reserved_quantity: int = Field(default=0, ge=0, description="Cantidad reservada")
    status: ProductStatusDTO = Field(
        default=ProductStatusDTO.ACTIVE, description="Estado del producto"
    )

    @validator("sku")
    def validate_sku(cls, v):
        if len(v) < 3:
            raise ValueError("SKU debe tener al menos 3 caracteres")
        return v.upper()


class ProductUpdateDTO(BaseModel):
    """DTO para actualizar un producto"""

    name: str | None = Field(
        None, min_length=1, max_length=200, description="Nombre del producto"
    )
    description: str | None = Field(
        None, max_length=1000, description="Descripción del producto"
    )
    sku: str | None = Field(
        None, min_length=3, max_length=50, description="SKU del producto"
    )
    price: float | None = Field(None, gt=0, description="Precio del producto")
    stock_quantity: int | None = Field(None, ge=0, description="Cantidad en stock")
    status: ProductStatusDTO | None = Field(None, description="Estado del producto")

    @validator("sku")
    def validate_sku(cls, v):
        if v is not None and len(v) < 3:
            raise ValueError("SKU debe tener al menos 3 caracteres")
        return v.upper() if v else v


class ProductResponseDTO(BaseModel):
    """DTO para respuesta de producto"""

    id: str = Field(..., description="ID único del producto")
    name: str = Field(..., description="Nombre del producto")
    description: str | None = Field(None, description="Descripción del producto")
    sku: str = Field(..., description="SKU del producto")
    price: float = Field(..., description="Precio del producto")
    stock_quantity: int = Field(..., description="Cantidad en stock")
    reserved_quantity: int = Field(..., description="Cantidad reservada")
    available_quantity: int = Field(..., description="Cantidad disponible")
    status: ProductStatusDTO = Field(..., description="Estado del producto")
    is_low_stock: bool = Field(..., description="Indica si el stock está bajo")
    is_out_of_stock: bool = Field(..., description="Indica si está agotado")
    created_at: datetime = Field(..., description="Fecha de creación")
    updated_at: datetime = Field(..., description="Fecha de actualización")

    class Config:
        from_attributes = True


class StockReservationResponseDTO(BaseModel):
    """DTO para respuesta de reserva de stock"""

    id: str = Field(..., description="ID único de la reserva")
    order_id: str = Field(..., description="ID de la orden")
    product_id: str = Field(..., description="ID del producto")
    quantity: int = Field(..., description="Cantidad reservada")
    status: ReservationStatusDTO = Field(..., description="Estado de la reserva")
    expires_at: datetime = Field(..., description="Fecha de expiración")
    is_expired: bool = Field(..., description="Indica si la reserva ha expirado")
    created_at: datetime = Field(..., description="Fecha de creación")
    updated_at: datetime = Field(..., description="Fecha de actualización")

    class Config:
        from_attributes = True


class AddStockDTO(BaseModel):
    """DTO para agregar stock"""

    quantity: int = Field(..., gt=0, description="Cantidad a agregar")


class AddStockResponseDTO(BaseModel):
    """DTO para respuesta de agregar stock"""

    message: str = Field(..., description="Mensaje de confirmación")
    product_id: str = Field(..., description="ID del producto")
    quantity_added: int = Field(..., description="Cantidad agregada")
    new_stock: int = Field(..., description="Nuevo stock total")


class ProcessExpiredReservationsResponseDTO(BaseModel):
    """DTO para respuesta de procesar reservas expiradas"""

    message: str = Field(..., description="Mensaje de confirmación")
    processed_count: int = Field(..., description="Número de reservas procesadas")


class HealthResponseDTO(BaseModel):
    """DTO para respuesta de health check"""

    status: str = Field(..., description="Estado del servicio")
    service: str = Field(..., description="Nombre del servicio")
    kafka_connected: bool = Field(..., description="Estado de conexión con Kafka")


class ErrorResponseDTO(BaseModel):
    """DTO para respuestas de error"""

    detail: str = Field(..., description="Detalle del error")
    error_code: str | None = Field(None, description="Código de error")
    timestamp: datetime = Field(
        default_factory=datetime.utcnow, description="Timestamp del error"
    )
