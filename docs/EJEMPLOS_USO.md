# Ejemplos de Uso - Sistema de Microservicios E-commerce

## 🚀 Inicio Rápido

### 1. Levantar el Sistema

```bash
# Clonar el repositorio (si no lo has hecho)
git clone <tu-repositorio>
cd kafka-microservices

# Levantar todos los servicios
docker-compose up -d

# Ver logs en tiempo real
docker-compose logs -f

# Ver logs de un servicio específico
docker-compose logs -f orders-service
```

### 2. Verificar que todo esté funcionando

```bash
# Verificar estado de los contenedores
docker-compose ps

# Probar health checks
curl http://localhost:8001/health
curl http://localhost:8002/health
curl http://localhost:8003/health
curl http://localhost:8004/health
```

### 3. Ejecutar pruebas automáticas

```bash
# Instalar dependencias para el script de prueba
pip install requests

# Ejecutar script de prueba
python test_system.py
```

## 📋 Endpoints Disponibles

### Orders Service (Puerto 8001)

#### Crear una Orden
```bash
curl -X POST http://localhost:8001/orders/ \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": "customer_123",
    "items": [
      {
        "product_id": "prod_001",
        "quantity": 2,
        "unit_price": 29.99,
        "product_name": "Laptop Gaming"
      }
    ],
    "shipping_address": {
      "street": "123 Main St",
      "city": "Buenos Aires",
      "state": "Buenos Aires",
      "postal_code": "1001",
      "country": "Argentina"
    }
  }'
```

#### Obtener una Orden
```bash
curl http://localhost:8001/orders/{order_id}
```

#### Obtener Órdenes de un Cliente
```bash
curl http://localhost:8001/orders/customer/{customer_id}
```

#### Procesar Pago de una Orden
```bash
curl -X POST http://localhost:8001/orders/{order_id}/payment \
  -H "Content-Type: application/json" \
  -d '{
    "payment_id": "pay_123456"
  }'
```

#### Cancelar una Orden
```bash
curl -X POST http://localhost:8001/orders/{order_id}/cancel \
  -H "Content-Type: application/json" \
  -d '{
    "reason": "Cliente solicitó cancelación"
  }'
```

### Payments Service (Puerto 8002)

#### Procesar un Pago
```bash
curl -X POST http://localhost:8002/payments/ \
  -H "Content-Type: application/json" \
  -d '{
    "order_id": "order_123",
    "customer_id": "customer_123",
    "amount": 59.98,
    "currency": "USD",
    "payment_method": "credit_card",
    "card_details": {
      "number": "1234",
      "expiry_month": 12,
      "expiry_year": 2025,
      "cvv": "123",
      "holder_name": "John Doe"
    }
  }'
```

#### Obtener un Pago
```bash
curl http://localhost:8002/payments/{payment_id}
```

### Inventory Service (Puerto 8003)

#### Reservar Inventario
```bash
curl -X POST http://localhost:8003/inventory/reserve \
  -H "Content-Type: application/json" \
  -d '{
    "order_id": "order_123",
    "product_id": "prod_001",
    "quantity": 2
  }'
```

#### Liberar Inventario
```bash
curl -X POST http://localhost:8003/inventory/release \
  -H "Content-Type: application/json" \
  -d '{
    "order_id": "order_123",
    "product_id": "prod_001",
    "quantity": 2,
    "reason": "Orden cancelada"
  }'
```

### Notifications Service (Puerto 8004)

#### Enviar Notificación por Email
```bash
curl -X POST http://localhost:8004/notifications/ \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "customer_123",
    "type": "email",
    "subject": "Orden confirmada",
    "message": "Tu orden ha sido confirmada exitosamente.",
    "to_email": "customer@example.com"
  }'
```

#### Enviar Notificación SMS
```bash
curl -X POST http://localhost:8004/notifications/ \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "customer_123",
    "type": "sms",
    "subject": "Orden confirmada",
    "message": "Tu orden ha sido confirmada.",
    "phone_number": "+1234567890"
  }'
```

## 🔄 Flujo Completo de E-commerce

### 1. Crear Orden
```bash
# Crear una orden
ORDER_RESPONSE=$(curl -s -X POST http://localhost:8001/orders/ \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": "customer_123",
    "items": [
      {
        "product_id": "prod_001",
        "quantity": 1,
        "unit_price": 99.99,
        "product_name": "Smartphone"
      }
    ],
    "shipping_address": {
      "street": "456 Oak Ave",
      "city": "Córdoba",
      "state": "Córdoba",
      "postal_code": "5000",
      "country": "Argentina"
    }
  }')

# Extraer order_id
ORDER_ID=$(echo $ORDER_RESPONSE | jq -r '.id')
echo "Orden creada: $ORDER_ID"
```

### 2. Reservar Inventario
```bash
# Reservar inventario
curl -X POST http://localhost:8003/inventory/reserve \
  -H "Content-Type: application/json" \
  -d "{
    \"order_id\": \"$ORDER_ID\",
    \"product_id\": \"prod_001\",
    \"quantity\": 1
  }"
```

### 3. Procesar Pago
```bash
# Procesar pago
PAYMENT_RESPONSE=$(curl -s -X POST http://localhost:8002/payments/ \
  -H "Content-Type: application/json" \
  -d "{
    \"order_id\": \"$ORDER_ID\",
    \"customer_id\": \"customer_123\",
    \"amount\": 99.99,
    \"currency\": \"USD\",
    \"payment_method\": \"credit_card\",
    \"card_details\": {
      \"number\": \"1234\",
      \"expiry_month\": 12,
      \"expiry_year\": 2025,
      \"cvv\": \"123\",
      \"holder_name\": \"John Doe\"
    }
  }")

PAYMENT_ID=$(echo $PAYMENT_RESPONSE | jq -r '.id')
echo "Pago procesado: $PAYMENT_ID"
```

### 4. Confirmar Pago en la Orden
```bash
# Confirmar pago en la orden
curl -X POST http://localhost:8001/orders/$ORDER_ID/payment \
  -H "Content-Type: application/json" \
  -d "{
    \"payment_id\": \"$PAYMENT_ID\"
  }"
```

### 5. Enviar Notificación
```bash
# Enviar notificación de confirmación
curl -X POST http://localhost:8004/notifications/ \
  -H "Content-Type: application/json" \
  -d "{
    \"user_id\": \"customer_123\",
    \"type\": \"email\",
    \"subject\": \"Orden confirmada\",
    \"message\": \"Tu orden $ORDER_ID ha sido confirmada y pagada exitosamente.\",
    \"to_email\": \"customer@example.com\"
  }"
```

## 🐳 Comandos Docker Útiles

### Ver logs de todos los servicios
```bash
docker-compose logs -f
```

### Ver logs de un servicio específico
```bash
docker-compose logs -f orders-service
docker-compose logs -f payments-service
docker-compose logs -f inventory-service
docker-compose logs -f notifications-service
```

### Reiniciar un servicio específico
```bash
docker-compose restart orders-service
```

### Ver estado de los contenedores
```bash
docker-compose ps
```

### Detener todos los servicios
```bash
docker-compose down
```

### Detener y eliminar volúmenes
```bash
docker-compose down -v
```

## 🔍 Monitoreo y Debugging

### Kafka UI
Accede a http://localhost:8080 para ver:
- Topics de Kafka
- Mensajes en tiempo real
- Consumidores y productores
- Métricas de rendimiento

### Health Checks
```bash
# Verificar salud de todos los servicios
curl http://localhost:8001/health
curl http://localhost:8002/health
curl http://localhost:8003/health
curl http://localhost:8004/health
```

### Logs de Kafka
```bash
# Ver logs de Kafka
docker-compose logs -f kafka

# Ver logs de Zookeeper
docker-compose logs -f zookeeper
```

## 🛠️ Desarrollo

### Agregar un nuevo microservicio

1. Crear directorio del servicio
2. Crear estructura DDD (domain, application, infrastructure, api)
3. Crear Dockerfile
4. Agregar al docker-compose.yml
5. Definir eventos de dominio
6. Implementar handlers de eventos

### Modificar configuración

Edita el archivo `docker-compose.yml` para:
- Cambiar puertos
- Agregar variables de entorno
- Modificar dependencias
- Agregar volúmenes

### Escalar servicios

```bash
# Escalar un servicio específico
docker-compose up -d --scale orders-service=3

# Ver instancias ejecutándose
docker-compose ps
```

## 🚨 Troubleshooting

### Servicio no responde
```bash
# Verificar logs
docker-compose logs -f [service-name]

# Verificar health check
curl http://localhost:[port]/health

# Reiniciar servicio
docker-compose restart [service-name]
```

### Kafka no funciona
```bash
# Verificar que Zookeeper esté funcionando
docker-compose logs zookeeper

# Verificar que Kafka esté funcionando
docker-compose logs kafka

# Verificar conectividad
docker-compose exec kafka kafka-topics --bootstrap-server localhost:9092 --list
```

### Base de datos no conecta
```bash
# Verificar logs de PostgreSQL
docker-compose logs postgres

# Verificar conectividad
docker-compose exec postgres psql -U user -d ecommerce -c "SELECT 1;"
```

## 📚 Recursos Adicionales

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Apache Kafka Documentation](https://kafka.apache.org/documentation/)
- [Domain-Driven Design](https://martinfowler.com/bliki/DomainDrivenDesign.html)
- [Microservices Patterns](https://microservices.io/patterns/)
- [Saga Pattern](https://microservices.io/patterns/data/saga.html) 