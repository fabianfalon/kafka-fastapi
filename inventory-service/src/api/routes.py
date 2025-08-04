from fastapi import APIRouter, Depends, HTTPException, Query
from motor.motor_asyncio import AsyncIOMotorDatabase
from shared.kafka_client import KafkaClient

from src.application.services import InventoryApplicationService
from src.domain.entities import Product
from src.infrastructure.database import get_db

from .dto import (
    HealthResponseDTO,
    ProductCreateDTO,
    ProductResponseDTO,
)
from .mappers import ProductMapper, ResponseMapper

router = APIRouter(prefix="/api/v1/inventory", tags=["inventory"])

# Variable global para el cliente Kafka (se inicializa en main.py)
kafka_client: KafkaClient = None


def set_kafka_client(client: KafkaClient):
    """Establece el cliente Kafka global"""
    global kafka_client
    kafka_client = client


def get_inventory_service(
    db: AsyncIOMotorDatabase = Depends(get_db),
) -> InventoryApplicationService:
    """Dependency para obtener el servicio de inventario"""
    global kafka_client
    if kafka_client is None:
        raise HTTPException(status_code=500, detail="Kafka client not initialized")
    return InventoryApplicationService(db, kafka_client)


@router.post("/products", response_model=ProductResponseDTO)
async def create_product(
    product_data: ProductCreateDTO,
    service: InventoryApplicationService = Depends(get_inventory_service),
):
    """Crea un nuevo producto"""
    try:
        # Convertir DTO a diccionario para el servicio
        product_dict = ProductMapper.from_create_dto(product_data)
        product = await service.create_product(product_dict)
        return ProductMapper.to_response_dto(product)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error creating product: {str(e)}")


@router.get("/products", response_model=list[ProductResponseDTO])
async def get_products(
    skip: int = Query(0, ge=0, description="Número de productos a saltar"),
    limit: int = Query(
        100, ge=1, le=1000, description="Número máximo de productos a retornar"
    ),
    service: InventoryApplicationService = Depends(get_inventory_service),
):
    """Obtiene todos los productos"""
    try:
        products = await service.get_all_products(skip, limit)
        return [ProductMapper.to_response_dto(product) for product in products]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting products: {str(e)}")


@router.get("/products/{product_id}", response_model=ProductResponseDTO)
async def get_product(
    product_id: str,
    service: InventoryApplicationService = Depends(get_inventory_service),
):
    """Obtiene un producto por ID"""
    try:
        product = await service.get_product(product_id)
        if not product:
            raise HTTPException(status_code=404, detail="Product not found")
        return ProductMapper.to_response_dto(product)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting product: {str(e)}")


@router.get("/products/sku/{sku}", response_model=ProductResponseDTO)
async def get_product_by_sku(
    sku: str, service: InventoryApplicationService = Depends(get_inventory_service)
):
    """Obtiene un producto por SKU"""
    try:
        product = await service.get_product_by_sku(sku)
        if not product:
            raise HTTPException(status_code=404, detail="Product not found")
        return ProductMapper.to_response_dto(product)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting product: {str(e)}")


@router.put("/products/{product_id}", response_model=Product)
async def update_product(
    product_id: str,
    product_data: dict,
    service: InventoryApplicationService = Depends(get_inventory_service),
):
    """Actualiza un producto"""
    try:
        product = await service.update_product(product_id, product_data)
        if not product:
            raise HTTPException(status_code=404, detail="Product not found")
        return product
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating product: {str(e)}")


@router.delete("/products/{product_id}")
async def delete_product(
    product_id: str,
    service: InventoryApplicationService = Depends(get_inventory_service),
):
    """Elimina un producto"""
    try:
        deleted = await service.delete_product(product_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Product not found")
        return {"message": "Product deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting product: {str(e)}")


@router.post("/products/{product_id}/stock")
async def add_stock(
    product_id: str,
    quantity: int,
    service: InventoryApplicationService = Depends(get_inventory_service),
):
    """Agrega stock a un producto"""
    try:
        if quantity <= 0:
            raise HTTPException(
                status_code=400, detail="Quantity must be greater than 0"
            )

        product = await service.add_stock(product_id, quantity)
        if not product:
            raise HTTPException(status_code=404, detail="Product not found")

        return {
            "message": "Stock added successfully",
            "product_id": product_id,
            "quantity_added": quantity,
            "new_stock": product.stock_quantity,
        }
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error adding stock: {str(e)}")


@router.get("/products/low-stock", response_model=list[Product])
async def get_low_stock_products(
    service: InventoryApplicationService = Depends(get_inventory_service),
):
    """Obtiene productos con stock bajo"""
    try:
        products = await service.get_low_stock_products()
        return products
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Error getting low stock products: {str(e)}"
        )


@router.post("/reservations/expired/process")
async def process_expired_reservations(
    service: InventoryApplicationService = Depends(get_inventory_service),
):
    """Procesa reservas expiradas"""
    try:
        processed_count = await service.process_expired_reservations()
        return {
            "message": f"Processed {processed_count} expired reservations",
            "processed_count": processed_count,
        }
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Error processing expired reservations: {str(e)}"
        )


@router.get("/health", response_model=HealthResponseDTO)
async def health_check():
    """Health check del servicio"""
    global kafka_client
    kafka_connected = kafka_client is not None and kafka_client.is_connected()

    return ResponseMapper.to_health_response("inventory-service", kafka_connected)
