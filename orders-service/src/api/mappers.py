"""
Mappers para convertir entre entidades de dominio y DTOs
"""

from ..domain.entities import Order
from ..domain.value_objects import ValueObjectFactory
from .dto import AddressResponse, CreateOrderRequest, OrderItemResponse, OrderResponse


class OrderMapper:
    """Mapper para convertir entre entidades de dominio y DTOs"""

    @staticmethod
    def dto_to_domain(request: CreateOrderRequest) -> Order:
        """Convierte un DTO de request a entidad de dominio"""
        # Convertir items
        items = []
        for item_dto in request.items:
            unit_price = ValueObjectFactory.create_money(item_dto.unit_price)
            item = ValueObjectFactory.create_order_item(
                product_id=item_dto.product_id,
                quantity=item_dto.quantity,
                unit_price=unit_price,
                product_name=item_dto.product_name,
            )
            items.append(item)

        # Convertir direcciones
        shipping_address = ValueObjectFactory.create_address(
            street=request.shipping_address.street,
            city=request.shipping_address.city,
            state=request.shipping_address.state,
            postal_code=request.shipping_address.postal_code,
            country=request.shipping_address.country,
        )

        billing_address = None
        if request.billing_address:
            billing_address = ValueObjectFactory.create_address(
                street=request.billing_address.street,
                city=request.billing_address.city,
                state=request.billing_address.state,
                postal_code=request.billing_address.postal_code,
                country=request.billing_address.country,
            )

        # Crear orden
        from ..domain.entities import OrderFactory

        return OrderFactory.create_order(
            customer_id=request.customer_id,
            items=items,
            shipping_address=shipping_address,
            billing_address=billing_address,
            notes=request.notes,
        )

    @staticmethod
    def domain_to_response(order: Order) -> OrderResponse:
        """Convierte una entidad de dominio a DTO de respuesta"""
        # Convertir items
        items = []
        for item in order.items:
            items.append(
                OrderItemResponse(
                    product_id=item.product_id,
                    quantity=item.quantity,
                    unit_price=item.unit_price.amount,
                    product_name=item.product_name,
                    total_price=item.total_price.amount,
                )
            )

        # Convertir direcciones
        shipping_address = AddressResponse(
            street=order.shipping_address.street,
            city=order.shipping_address.city,
            state=order.shipping_address.state,
            postal_code=order.shipping_address.postal_code,
            country=order.shipping_address.country,
        )

        billing_address = None
        if order.billing_address:
            billing_address = AddressResponse(
                street=order.billing_address.street,
                city=order.billing_address.city,
                state=order.billing_address.state,
                postal_code=order.billing_address.postal_code,
                country=order.billing_address.country,
            )

        return OrderResponse(
            id=order.id.value,
            customer_id=order.customer_id.value,
            items=items,
            status=order.status.value,
            total_amount=order.total_amount.amount,
            currency=order.total_amount.currency,
            shipping_address=shipping_address,
            billing_address=billing_address,
            payment_id=order.payment_id.value if order.payment_id else None,
            notes=order.notes,
            created_at=order.created_at.isoformat() if order.created_at else None,
            updated_at=order.updated_at.isoformat() if order.updated_at else None,
            item_count=order.item_count,
            is_paid=order.is_paid,
            is_cancelled=order.is_cancelled,
        )

    @staticmethod
    def domain_list_to_response(orders: list[Order]) -> list[OrderResponse]:
        """Convierte una lista de entidades de dominio a DTOs de respuesta"""
        return [OrderMapper.domain_to_response(order) for order in orders]
