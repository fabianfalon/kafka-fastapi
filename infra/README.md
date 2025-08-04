# Infraestructura

Esta carpeta contiene todos los archivos de configuración de infraestructura del proyecto.

## Archivos

- `docker-compose.yml` - Configuración de desarrollo con hot reload
- `docker-compose.prod.yml` - Configuración de producción
- `nginx.conf` - Configuración de Nginx (reverse proxy)

## Comandos Útiles

Desde la raíz del proyecto, puedes usar:

```bash
# Desarrollo
make dev                    # Levantar servicios principales
make dev-full              # Levantar todos los servicios
make dev-build             # Construir y levantar

# Producción
make prod                  # Levantar en modo producción
make prod-build           # Construir y levantar en producción

# Monitoreo
make status               # Estado de servicios
make logs                 # Logs de servicios principales
make infra-logs           # Logs de infraestructura (Kafka, DBs)
make health               # Health checks

# Base de datos
make db-postgres          # Conectar a PostgreSQL
make db-mongo             # Conectar a MongoDB
make db-reset             # Resetear bases de datos

# Utilidades
make clean                # Limpiar todo
make restart              # Reiniciar servicios
make down                 # Detener servicios
```

## Estructura de Servicios

### Infraestructura Base
- **PostgreSQL** (puerto 5432) - Base de datos para orders-service
- **MongoDB** (puerto 27017) - Base de datos para inventory-service
- **Redis** (puerto 6379) - Cache compartido
- **Kafka** (puerto 9092) - Message broker
- **Zookeeper** - Coordinador de Kafka
- **Kafka UI** (puerto 9090) - Interfaz web para monitorear Kafka

### Microservicios
- **orders-service** (puerto 8001) - Gestión de órdenes
- **inventory-service** (puerto 8003) - Gestión de inventario

### Opcional
- **Nginx** (puerto 80) - Reverse proxy (comentado por defecto)

## Variables de Entorno

Los servicios están configurados con las siguientes variables de entorno:

### Orders Service
- `DATABASE_URL`: Conexión a PostgreSQL
- `REDIS_URL`: Conexión a Redis
- `KAFKA_BOOTSTRAP_SERVERS`: Conexión a Kafka
- `SERVICE_NAME`: Nombre del servicio
- `SERVICE_PORT`: Puerto del servicio
- `LOG_LEVEL`: Nivel de logging

### Inventory Service
- `MONGODB_URL`: Conexión a MongoDB
- `MONGODB_DATABASE`: Nombre de la base de datos
- `REDIS_URL`: Conexión a Redis
- `KAFKA_BOOTSTRAP_SERVERS`: Conexión a Kafka
- `SERVICE_NAME`: Nombre del servicio
- `SERVICE_PORT`: Puerto del servicio
- `LOG_LEVEL`: Nivel de logging

## Volúmenes

- `postgres_data`: Datos persistentes de PostgreSQL
- `mongo_data`: Datos persistentes de MongoDB
- `redis_data`: Datos persistentes de Redis

## Redes

- `ecommerce-network`: Red interna para comunicación entre servicios 