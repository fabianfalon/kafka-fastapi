from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Configuración de base de datos
    DATABASE_URL: str = "postgresql://user:password@128.0.0.1:5432/ecommerce"

    # Configuración de Redis
    REDIS_URL: str = "redis://redis:6379"

    # Configuración de Kafka
    KAFKA_BOOTSTRAP_SERVERS: str = "kafka:9092"
    KAFKA_GROUP_ID: str = "ecommerce-group"

    # Configuración de servicios
    SERVICE_NAME: str = "microservice"
    SERVICE_PORT: int = 8000

    # Configuración de logging
    LOG_LEVEL: str = "INFO"

    class Config:
        env_file = ".env"


# Configuración de eventos Kafka
KAFKA_TOPICS = {
    "ORDER_CREATED": "order.created",
    "ORDER_PAID": "order.paid",
    "ORDER_CANCELLED": "order.cancelled",
    "INVENTORY_RESERVED": "inventory.reserved",
    "INVENTORY_RELEASED": "inventory.released",
    "PAYMENT_PROCESSED": "payment.processed",
    "PAYMENT_FAILED": "payment.failed",
    "NOTIFICATION_SENT": "notification.sent",
}


# Configuración de compensación
COMPENSATION_ACTIONS = {
    "ORDER_CREATED": "CANCEL_ORDER",
    "INVENTORY_RESERVED": "RELEASE_INVENTORY",
    "PAYMENT_PROCESSED": "REFUND_PAYMENT",
}
