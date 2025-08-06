# Inventory Service

Microservicio de gestión de inventario siguiendo principios de Domain-Driven Design (DDD) y arquitectura hexagonal.

## 🏗️ Arquitectura

### Estructura de Capas

```
src/
├── domain/                 # Capa de dominio (núcleo de negocio)
│   ├── entities.py        # Entidades de dominio (Product, StockReservation)
│   ├── value_objects.py   # Objetos de valor (ProductId, SKU, Money, etc.)
│   └── repositories.py    # Repositorios abstractos (interfaces)
├── application/           # Capa de aplicación (casos de uso)
│   ├── services.py       # Servicios de aplicación
│   ├── event_handlers.py # Manejadores de eventos Kafka
│   └── event_consumer.py # Consumidor de eventos Kafka
├── infrastructure/        # Capa de infraestructura
│   ├── database.py       # Configuración de base de datos
│   ├── product_repository.py      # Implementación MongoDB de ProductRepository
│   ├── stock_reservation_repository.py  # Implementación MongoDB de StockReservationRepository
│   └── dependencies.py   # Inyección de dependencias
└── api/                  # Capa de API
    ├── routes.py         # Endpoints REST
    ├── dto.py           # Objetos de transferencia de datos
    └── mappers.py       # Mapeadores entre dominio y API
```

## 🔄 Flujo de Eventos

### Eventos Recibidos

- **`order.created`**: Reserva inventario para una nueva orden
- **`order.cancelled`**: Libera inventario reservado
- **`order.paid`**: Confirma inventario para orden pagada

### Eventos Publicados

- **`inventory.reserved`**: Inventario reservado exitosamente
- **`inventory.released`**: Inventario liberado (con idempotencia)
- **`order.cancelled`**: Orden cancelada automáticamente por falta de inventario

### Validación Automática de Inventario

El servicio implementa validación automática que puede resultar en la cancelación automática de órdenes:

#### Casos de Cancelación Automática

1. **Producto No Existe**: Si la orden contiene un producto que no existe en el inventario
2. **Stock Insuficiente**: Si la cantidad solicitada excede el stock disponible
3. **Cantidad Inválida**: Si la cantidad es 0 o negativa
4. **Error de Reserva**: Si hay un error técnico al reservar el stock

#### Flujo de Validación

```
1. Orden creada → order.created
2. Inventory service valida:
   ✅ Producto existe
   ✅ Stock suficiente
   ✅ Cantidad válida
3. Si todo OK → inventory.reserved
4. Si falla → order.cancelled (automático)
```

#### Ejemplo de Evento de Cancelación Automática

```json
{
  "event_type": "order.cancelled",
  "source_service": "inventory-service",
  "data": {
    "order_id": "order-123",
    "reason": "Falta de inventario",
    "validation_errors": [
      "Producto ABC123: no existe",
      "Producto XYZ789: stock insuficiente (solicitado: 10, disponible: 5)"
    ],
    "cancelled_by": "inventory-service",
    "cancelled_at": "2025-08-06T07:13:27.150638"
  }
}
```

## 🚀 Endpoints API

### Productos

- `GET /api/v1/inventory/products` - Listar productos
- `POST /api/v1/inventory/products` - Crear producto
- `GET /api/v1/inventory/products/{product_id}` - Obtener producto
- `PUT /api/v1/inventory/products/{product_id}` - Actualizar producto
- `DELETE /api/v1/inventory/products/{product_id}` - Eliminar producto
- `POST /api/v1/inventory/products/{product_id}/stock` - Agregar stock

### Reservas

- `GET /api/v1/inventory/reservations` - Listar reservas
- `GET /api/v1/inventory/reservations/{reservation_id}` - Obtener reserva

## 🛠️ Desarrollo Local

### Prerrequisitos

- Python 3.12+
- MongoDB
- Apache Kafka

### Instalación

```bash
# Instalar dependencias
pip install -r requirements.txt

# Configurar variables de entorno
export MONGODB_URL="mongodb://localhost:27017"
export KAFKA_BOOTSTRAP_SERVERS="localhost:9092"

# Ejecutar servicio
python -m src.main
```

### Con Docker Compose

```bash
# Levantar todo el stack
make dev

# Solo inventory service
make dev-inventory
```

## 🧪 Testing

```bash
# Ejecutar tests
pytest

# Con coverage
pytest --cov=src
```

## 📊 Monitoreo

- **Health Check**: `GET /health`
- **Métricas**: Integración con Prometheus (pendiente)
- **Logs**: Structured logging con diferentes niveles

## 🔧 Configuración

Variables de entorno principales:

- `MONGODB_URL`: URL de conexión a MongoDB
- `KAFKA_BOOTSTRAP_SERVERS`: Servidores Kafka
- `SERVICE_NAME`: Nombre del servicio
- `LOG_LEVEL`: Nivel de logging

## 🚀 Despliegue

### Docker

```bash
# Build de imagen
docker build -t inventory-service .

# Ejecutar contenedor
docker run -p 8003:8003 inventory-service
```

### Kubernetes

```bash
# Aplicar manifiestos
kubectl apply -f k8s/
```

## 📈 Roadmap

- [ ] Métricas con Prometheus
- [ ] Cache con Redis
- [ ] Tests de integración
- [ ] Documentación OpenAPI
- [ ] Circuit breaker para Kafka
- [ ] Event sourcing 