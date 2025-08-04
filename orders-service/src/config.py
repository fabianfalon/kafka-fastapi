from shared.config import Settings


class OrderSettings(Settings):
    SERVICE_NAME: str = "orders-service"
    SERVICE_PORT: int = 8001

    # Configuración específica de órdenes
    ORDER_EXPIRATION_MINUTES: int = 30
    MAX_ITEMS_PER_ORDER: int = 50
    MIN_ORDER_AMOUNT: float = 1.0

    class Config:
        env_file = ".env"


settings = OrderSettings()
