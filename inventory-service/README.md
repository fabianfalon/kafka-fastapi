# Inventory Service

Microservicio de gestión de inventario implementado con Domain-Driven Design (DDD) y comunicación por eventos usando Apache Kafka.

## 🏗️ Arquitectura

El servicio sigue una arquitectura hexagonal (puertos y adaptadores) con las siguientes capas:

```
src/
├── domain/           # Capa de dominio (entidades, reglas de negocio)
├── application/      # Capa de aplicación (casos de uso, servicios)
├── infrastructure/   # Capa de infraestructura (base de datos, repositorios)
└── api/             # Capa de API (controladores, rutas)
```

## 🚀 Características

- **Gestión de Productos**: CRUD completo de productos con SKU único
- **Control de Stock**: Reserva, liberación y consumo de inventario
- **Reservas Temporales**: Sistema de reservas con expiración automática
- **Comunicación por Eventos**: Integración con Kafka para eventos asíncronos
- **Base de Datos MongoDB**: Almacenamiento de productos y reservas
- **API REST**: Endpoints para gestión de inventario

## 📋 Endpoints

### Productos

- `POST /api/v1/inventory/products` - Crear producto
- `GET /api/v1/inventory/products` - Listar productos
- `GET /api/v1/inventory/products/{product_id}` - Obtener producto por ID
- `GET /api/v1/inventory/products/sku/{sku}` - Obtener producto por SKU
- `PUT /api/v1/inventory/products/{product_id}` - Actualizar producto
- `DELETE /api/v1/inventory/products/{product_id}` - Eliminar producto
- `POST /api/v1/inventory/products/{product_id}/stock` - Agregar stock

### Inventario

- `GET /api/v1/inventory/products/low-stock` - Productos con stock bajo
- `POST /api/v1/inventory/reservations/expired/process` - Procesar reservas expiradas

### Health Check

- `GET /health` - Estado del servicio
- `GET /api/v1/inventory/health` - Estado específico del inventario

## 🔄 Eventos Kafka

### Eventos que consume:

- `order.created` - Crea reservas de inventario para una nueva orden
- `order.cancelled` - Libera inventario reservado cuando se cancela una orden
- `order.paid` - Confirma el inventario reservado cuando se paga una orden

### Eventos que publica:

- `inventory.reserved` - Notifica que se reservó inventario para una orden
- `inventory.released` - Notifica que se liberó inventario (cancelación, expiración)

## 🛠️ Configuración

### Variables de Entorno

```env
# Servicio
SERVICE_NAME=inventory-service
SERVICE_PORT=8003
LOG_LEVEL=INFO

# MongoDB
MONGODB_URL=mongodb://mongo:27017
MONGODB_DATABASE=inventory_db

# Kafka
KAFKA_BOOTSTRAP_SERVERS=kafka:29092
KAFKA_GROUP_ID=ecommerce-group

# Redis
REDIS_URL=redis://redis:6379

# Inventario
RESERVATION_TIMEOUT_MINUTES=30
LOW_STOCK_THRESHOLD=10
```

## 🐳 Docker

### Construir imagen

```bash
docker build -t inventory-service .
```

### Ejecutar con Docker Compose

```bash
docker-compose up inventory-service
```

## 📊 Base de Datos

### Colecciones MongoDB

#### `products`
```json
{
  "_id": "ObjectId",
  "id": "string",
  "name": "string",
  "description": "string",
  "sku": "string",
  "price": "number",
  "stock_quantity": "number",
  "reserved_quantity": "number",
  "status": "active|inactive|discontinued",
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

#### `stock_reservations`
```json
{
  "_id": "ObjectId",
  "id": "string",
  "order_id": "string",
  "product_id": "string",
  "quantity": "number",
  "status": "pending|confirmed|expired|cancelled",
  "expires_at": "datetime",
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

## 🌱 Datos de Ejemplo

Para poblar la base de datos con productos de ejemplo:

```bash
cd inventory-service
python seed_data.py
```

## 🔍 Monitoreo

### Health Check

```bash
curl http://localhost:8003/health
```

### Estado del Inventario

```bash
curl http://localhost:8003/api/v1/inventory/health
```

### Productos con Stock Bajo

```bash
curl http://localhost:8003/api/v1/inventory/products/low-stock
```

## 🔄 Flujo de Trabajo

1. **Creación de Orden**: El servicio recibe `order.created` y reserva inventario
2. **Pago Exitoso**: Al recibir `order.paid`, confirma las reservas y consume stock
3. **Cancelación**: Al recibir `order.cancelled`, libera el inventario reservado
4. **Expiración**: Proceso automático que libera reservas expiradas

## 🧪 Testing

```bash
# Ejecutar tests (cuando estén implementados)
pytest tests/

# Ejecutar con coverage
pytest --cov=src tests/
```

## 📝 Logs

Los logs incluyen:
- Operaciones de CRUD de productos
- Reservas y liberaciones de inventario
- Eventos Kafka recibidos y publicados
- Errores y excepciones

## 🔧 Desarrollo

### Estructura de Archivos

```
inventory-service/
├── src/
│   ├── domain/
│   │   └── entities.py          # Entidades de dominio
│   ├── application/
│   │   └── services.py          # Servicios de aplicación
│   ├── infrastructure/
│   │   ├── database.py          # Configuración de BD
│   │   └── repositories.py      # Repositorios
│   ├── api/
│   │   └── routes.py            # Rutas de la API
│   ├── config.py                # Configuración
│   └── main.py                  # Punto de entrada
├── requirements.txt             # Dependencias
├── Dockerfile                   # Imagen Docker
├── seed_data.py                # Datos de ejemplo
└── README.md                   # Este archivo
```

### Agregar Nuevas Funcionalidades

1. **Entidades**: Agregar en `src/domain/entities.py`
2. **Repositorios**: Implementar en `src/infrastructure/repositories.py`
3. **Servicios**: Agregar lógica en `src/application/services.py`
4. **API**: Crear endpoints en `src/api/routes.py`
5. **Eventos**: Definir en `shared/events.py` si es necesario 