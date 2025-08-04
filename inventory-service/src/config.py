from shared.config import Settings


class InventorySettings(Settings):
    SERVICE_NAME: str = "inventory-service"
    SERVICE_PORT: int = 8003

    # Configuración de MongoDB
    MONGODB_URL: str = "mongodb://mongo:27017"
    MONGODB_DATABASE: str = "inventory_db"

    # Configuración específica de inventario
    RESERVATION_TIMEOUT_MINUTES: int = 30
    LOW_STOCK_THRESHOLD: int = 10

    class Config:
        env_file = ".env"


settings = InventorySettings()
