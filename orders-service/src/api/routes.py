import logging

from fastapi import APIRouter, Depends, HTTPException, status
from shared.kafka_client import KafkaClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dto import (
    CancelOrderRequest,
    CreateOrderRequest,
    OrderListResponse,
    OrderResponse,
    ProcessPaymentRequest,
    SuccessResponse,
)
from src.api.mappers import OrderMapper
from src.application.services import OrderApplicationService
from src.config import settings
from src.infrastructure.database import get_db

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/orders", tags=["orders"])


async def get_kafka_client() -> KafkaClient:
    """Dependency para obtener cliente Kafka"""
    return KafkaClient(settings, settings.SERVICE_NAME)


async def get_order_service(
    db: AsyncSession = Depends(get_db),
    kafka_client: KafkaClient = Depends(get_kafka_client),
) -> OrderApplicationService:
    """Dependency para obtener servicio de aplicación de órdenes"""
    return OrderApplicationService(db, kafka_client)


@router.post("/", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
async def create_order(
    request: CreateOrderRequest,
    order_service: OrderApplicationService = Depends(get_order_service),
):
    """Crear una nueva orden"""
    try:
        order = OrderMapper.dto_to_domain(request)

        created_order = await order_service.create_order(order)

        return OrderMapper.domain_to_response(created_order)

    except ValueError as e:
        logger.error(f"Error de validación: {e}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error creando orden: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor",
        )


@router.get("/{order_id}", response_model=OrderResponse)
async def get_order(
    order_id: str, order_service: OrderApplicationService = Depends(get_order_service)
):
    """Obtener una orden por ID"""
    try:
        order = await order_service.get_order(order_id)
        if not order:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Orden no encontrada: {order_id}",
            )

        return OrderMapper.domain_to_response(order)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error obteniendo orden {order_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor",
        )


@router.get("/customer/{customer_id}", response_model=OrderListResponse)
async def get_customer_orders(
    customer_id: str,
    order_service: OrderApplicationService = Depends(get_order_service),
):
    """Obtener todas las órdenes de un cliente"""
    try:
        orders = await order_service.get_customer_orders(customer_id)

        order_responses = OrderMapper.domain_list_to_response(orders)
        return OrderListResponse(orders=order_responses, total=len(order_responses))

    except Exception as e:
        logger.error(f"Error obteniendo órdenes del cliente {customer_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor",
        )


@router.post("/{order_id}/payment", response_model=OrderResponse)
async def process_payment(
    order_id: str,
    request: ProcessPaymentRequest,
    order_service: OrderApplicationService = Depends(get_order_service),
):
    """Procesar pago de una orden"""
    try:
        order = await order_service.process_payment(order_id, request.payment_id)

        return OrderMapper.domain_to_response(order)

    except ValueError as e:
        logger.error(f"Error procesando pago: {e}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error procesando pago para orden {order_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor",
        )


@router.post("/{order_id}/cancel", response_model=OrderResponse)
async def cancel_order(
    order_id: str,
    request: CancelOrderRequest,
    order_service: OrderApplicationService = Depends(get_order_service),
):
    """Cancelar una orden"""
    try:
        order = await order_service.cancel_order(order_id, request.reason)

        return OrderMapper.domain_to_response(order)

    except ValueError as e:
        logger.error(f"Error cancelando orden: {e}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error cancelando orden {order_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor",
        )


@router.get("/", response_model=OrderListResponse)
async def get_pending_orders(
    order_service: OrderApplicationService = Depends(get_order_service),
):
    """Obtener órdenes pendientes"""
    try:
        orders = await order_service.get_pending_orders()

        order_responses = OrderMapper.domain_list_to_response(orders)
        return OrderListResponse(orders=order_responses, total=len(order_responses))

    except Exception as e:
        logger.error(f"Error obteniendo órdenes pendientes: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor",
        )


@router.post("/cleanup/expired", response_model=SuccessResponse)
async def cleanup_expired_orders(
    order_service: OrderApplicationService = Depends(get_order_service),
):
    """Limpiar órdenes expiradas"""
    try:
        cancelled_count = await order_service.cleanup_expired_orders()

        return SuccessResponse(
            message=f"Se cancelaron {cancelled_count} órdenes expiradas",
            data={"cancelled_count": cancelled_count},
        )

    except Exception as e:
        logger.error(f"Error limpiando órdenes expiradas: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor",
        )
