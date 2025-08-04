"""
DTOs (Data Transfer Objects) para la capa de API
"""

from datetime import datetime

from pydantic import BaseModel, Field, validator


class OrderItemDTO(BaseModel):
    product_id: str = Field(..., description="ID del producto")
    quantity: int = Field(..., gt=0, description="Cantidad del producto")
    unit_price: float = Field(..., gt=0, description="Precio unitario")
    product_name: str = Field(..., description="Nombre del producto")

    @validator("quantity")
    def validate_quantity(cls, v):
        if v <= 0:
            raise ValueError("La cantidad debe ser mayor a 0")
        return v


class AddressDTO(BaseModel):
    street: str = Field(..., description="Calle")
    city: str = Field(..., description="Ciudad")
    state: str = Field(..., description="Estado/Provincia")
    postal_code: str = Field(..., description="Código postal")
    country: str = Field(..., description="País")


class CreateOrderRequest(BaseModel):
    customer_id: str = Field(..., description="ID del cliente")
    items: list[OrderItemDTO] = Field(..., description="Lista de items en la orden")
    shipping_address: AddressDTO = Field(..., description="Dirección de envío")
    billing_address: AddressDTO | None = Field(
        None, description="Dirección de facturación"
    )
    notes: str | None = Field(None, description="Notas adicionales")

    @validator("items")
    def validate_items(cls, v):
        if not v:
            raise ValueError("La orden debe tener al menos un item")
        return v


class ProcessPaymentRequest(BaseModel):
    payment_id: str = Field(..., description="ID del pago")


class CancelOrderRequest(BaseModel):
    reason: str | None = Field(None, description="Razón de la cancelación")


class OrderItemResponse(BaseModel):
    product_id: str
    quantity: int
    unit_price: float
    product_name: str
    total_price: float


class AddressResponse(BaseModel):
    street: str
    city: str
    state: str
    postal_code: str
    country: str


class OrderResponse(BaseModel):
    id: str
    customer_id: str
    items: list[OrderItemResponse]
    status: str
    total_amount: float
    currency: str
    shipping_address: AddressResponse
    billing_address: AddressResponse | None
    payment_id: str | None
    notes: str | None
    created_at: datetime
    updated_at: datetime
    item_count: int
    is_paid: bool
    is_cancelled: bool


class OrderListResponse(BaseModel):
    orders: list[OrderResponse]
    total: int


class ErrorResponse(BaseModel):
    error: str
    message: str
    details: dict | None = None


class SuccessResponse(BaseModel):
    message: str
    data: dict | None = None
