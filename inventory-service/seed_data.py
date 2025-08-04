#!/usr/bin/env python3
"""
Script para poblar la base de datos de inventario con productos de ejemplo
"""

import asyncio
import os
import sys

# Agregar el directorio src al path
sys.path.append(os.path.join(os.path.dirname(__file__), "src"))

# Agregar el directorio padre al path para acceder a shared
sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

from shared.kafka_client import KafkaClient
from src.application.services import InventoryApplicationService
from src.config import settings
from src.infrastructure.database import get_db, init_db


async def seed_products():
    """Pobla la base de datos con productos de ejemplo"""

    # Inicializar base de datos
    await init_db()

    # Crear cliente Kafka mock para el servicio
    kafka_client = KafkaClient(settings, settings.SERVICE_NAME)

    # Obtener servicio de aplicación
    async for db in get_db():
        service = InventoryApplicationService(db, kafka_client)
        break

    # Productos de ejemplo
    sample_products = [
        {
            "name": "Laptop Dell XPS 13",
            "description": "Laptop ultrabook de 13 pulgadas con procesador Intel i7",
            "sku": "LAP-DELL-XPS13",
            "price": 1299.99,
            "stock_quantity": 50,
            "reserved_quantity": 0,
            "status": "active",
        },
        {
            "name": "iPhone 15 Pro",
            "description": "Smartphone Apple con cámara de 48MP y chip A17 Pro",
            "sku": "PHONE-IPHONE15PRO",
            "price": 999.99,
            "stock_quantity": 100,
            "reserved_quantity": 0,
            "status": "active",
        },
        {
            "name": 'Samsung 4K Smart TV 55"',
            "description": "Televisor Samsung 4K de 55 pulgadas con Smart TV",
            "sku": "TV-SAMSUNG-55-4K",
            "price": 799.99,
            "stock_quantity": 25,
            "reserved_quantity": 0,
            "status": "active",
        },
        {
            "name": "AirPods Pro",
            "description": "Auriculares inalámbricos Apple con cancelación de ruido",
            "sku": "AUDIO-AIRPODS-PRO",
            "price": 249.99,
            "stock_quantity": 200,
            "reserved_quantity": 0,
            "status": "active",
        },
        {
            "name": "MacBook Air M2",
            "description": "Laptop Apple con chip M2 y 13.6 pulgadas",
            "sku": "LAP-MACBOOK-AIR-M2",
            "price": 1199.99,
            "stock_quantity": 30,
            "reserved_quantity": 0,
            "status": "active",
        },
        {
            "name": "iPad Air",
            "description": "Tablet Apple con chip M1 y 10.9 pulgadas",
            "sku": "TABLET-IPAD-AIR",
            "price": 599.99,
            "stock_quantity": 75,
            "reserved_quantity": 0,
            "status": "active",
        },
        {
            "name": "Sony WH-1000XM4",
            "description": "Auriculares Sony con cancelación de ruido líder en la industria",
            "sku": "AUDIO-SONY-WH1000XM4",
            "price": 349.99,
            "stock_quantity": 60,
            "reserved_quantity": 0,
            "status": "active",
        },
        {
            "name": "Nintendo Switch OLED",
            "description": "Consola de videojuegos Nintendo Switch con pantalla OLED",
            "sku": "GAME-NINTENDO-SWITCH-OLED",
            "price": 349.99,
            "stock_quantity": 40,
            "reserved_quantity": 0,
            "status": "active",
        },
        {
            "name": "Canon EOS R6",
            "description": "Cámara mirrorless Canon EOS R6 con sensor full-frame",
            "sku": "CAM-CANON-EOS-R6",
            "price": 2499.99,
            "stock_quantity": 15,
            "reserved_quantity": 0,
            "status": "active",
        },
        {
            "name": "DJI Mini 3 Pro",
            "description": "Drone DJI Mini 3 Pro con cámara 4K y peso inferior a 250g",
            "sku": "DRONE-DJI-MINI3-PRO",
            "price": 759.99,
            "stock_quantity": 20,
            "reserved_quantity": 0,
            "status": "active",
        },
    ]

    print("🌱 Poblando base de datos con productos de ejemplo...")

    created_count = 0
    for product_data in sample_products:
        try:
            product = await service.create_product(product_data)
            print(f"✅ Producto creado: {product.name} (SKU: {product.sku})")
            created_count += 1
        except Exception as e:
            print(f"❌ Error creando producto {product_data['name']}: {e}")

    print(f"\n🎉 Proceso completado. {created_count} productos creados exitosamente.")

    # Cerrar conexiones
    kafka_client.close()


if __name__ == "__main__":
    asyncio.run(seed_products())
