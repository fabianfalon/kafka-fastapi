import uuid
from datetime import datetime

from sqlalchemy import Column, DateTime, Enum as SQLEnum, Float, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from src.config import settings

# Crear engine asíncrono
engine = create_async_engine(
    settings.DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://"), echo=True
)

# Crear sesión asíncrona
AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

# Base para modelos
Base = declarative_base()


class OrderModel(Base):
    """Modelo de base de datos para órdenes"""

    __tablename__ = "orders"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id = Column(String, nullable=False, index=True)
    status = Column(
        SQLEnum(
            "pending",
            "confirmed",
            "paid",
            "shipped",
            "delivered",
            "cancelled",
            name="order_status",
        ),
        nullable=False,
        default="pending",
    )
    total_amount = Column(Float, nullable=False)
    currency = Column(String, default="USD")
    shipping_address = Column(Text, nullable=False)  # JSON serializado
    billing_address = Column(Text)  # JSON serializado
    payment_id = Column(String)
    notes = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class OrderItemModel(Base):
    """Modelo de base de datos para items de orden"""

    __tablename__ = "order_items"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    order_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    product_id = Column(String, nullable=False)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Float, nullable=False)
    product_name = Column(String, nullable=False)


class OrderEventModel(Base):
    """Modelo para almacenar eventos de dominio"""

    __tablename__ = "order_events"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    order_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    event_type = Column(String, nullable=False)
    event_data = Column(Text, nullable=False)  # JSON serializado
    correlation_id = Column(String, nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)


async def get_db():
    """Dependency para obtener sesión de base de datos"""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


async def init_db():
    """Inicializa la base de datos"""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
