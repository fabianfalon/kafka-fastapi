# Makefile para el proyecto de microservicios

.PHONY: help dev dev-build prod prod-build clean logs test

# Variables
COMPOSE_DEV = docker-compose -f infra/docker-compose.yml
COMPOSE_PROD = docker-compose -f infra/docker-compose.prod.yml

help: ## Mostrar ayuda
	@echo "Comandos disponibles:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

# Desarrollo
dev: ## Levantar servicios en modo desarrollo (con hot reload)
	$(COMPOSE_DEV) up orders-service inventory-service kafka-ui

dev-build: ## Construir y levantar servicios en modo desarrollo
	$(COMPOSE_DEV) up --build orders-service inventory-service

dev-full: ## Levantar todos los servicios en modo desarrollo
	$(COMPOSE_DEV) up

dev-full-build: ## Construir y levantar todos los servicios en modo desarrollo
	$(COMPOSE_DEV) up --build

# Producción
prod: ## Levantar servicios en modo producción
	$(COMPOSE_PROD) up -d

prod-build: ## Construir y levantar servicios en modo producción
	$(COMPOSE_PROD) up --build -d

# Utilidades
logs: ## Ver logs de los servicios
	$(COMPOSE_DEV) logs -f orders-service inventory-service

logs-full: ## Ver logs de todos los servicios
	$(COMPOSE_DEV) logs -f

clean: ## Limpiar contenedores, redes y volúmenes
	$(COMPOSE_DEV) down -v --remove-orphans
	$(COMPOSE_PROD) down -v --remove-orphans
	docker system prune -f

restart: ## Reiniciar servicios
	$(COMPOSE_DEV) restart orders-service inventory-service

down: ## Detener servicios
	$(COMPOSE_DEV) down

# Testing
test: ## Ejecutar pruebas
	python test_order_creation.py

# Code Quality
install-ruff: ## Instalar ruff si no está disponible
	@if ! command -v ruff &> /dev/null; then \
		echo "Instalando ruff..."; \
		pip install ruff; \
	else \
		echo "ruff ya está instalado"; \
	fi

format: ## Formatear código con ruff
	@$(MAKE) install-ruff
	ruff format

lint: ## Lintear código con ruff
	@$(MAKE) install-ruff
	ruff check

format-lint: ## Formatear y lintear código
	$(MAKE) format
	$(MAKE) lint

check-all: ## Ejecutar todas las verificaciones (lint, format, test)
	$(MAKE) format-lint
	$(MAKE) test

fix: ## Corregir automáticamente problemas de linting
	@$(MAKE) install-ruff
	ruff check --fix

# Base de datos
db-reset: ## Resetear bases de datos
	$(COMPOSE_DEV) down -v
	$(COMPOSE_DEV) up -d postgres mongo redis

# Shell access
shell-orders: ## Abrir shell en orders-service
	$(COMPOSE_DEV) exec orders-service /bin/bash

shell-inventory: ## Abrir shell en inventory-service
	$(COMPOSE_DEV) exec inventory-service /bin/bash

# Database access
db-postgres: ## Conectar a PostgreSQL
	$(COMPOSE_DEV) exec postgres psql -U user -d ecommerce

db-mongo: ## Conectar a MongoDB
	$(COMPOSE_DEV) exec mongo mongosh

# Kafka
kafka-topics: ## Listar topics de Kafka
	docker exec ecommerce-kafka kafka-topics --bootstrap-server localhost:9092 --list

kafka-ui: ## Abrir Kafka UI
	$(COMPOSE_DEV) up kafka-ui

# Monitoreo
status: ## Mostrar estado de los servicios
	$(COMPOSE_DEV) ps

health: ## Verificar health de los servicios
	curl -f http://localhost:8001/health || echo "Orders service no disponible"
	curl -f http://localhost:8003/health || echo "Inventory service no disponible"

# Infraestructura
infra-logs: ## Ver logs de infraestructura (Kafka, DBs, etc.)
	$(COMPOSE_DEV) logs -f kafka postgres mongo redis

infra-status: ## Mostrar estado de infraestructura
	$(COMPOSE_DEV) ps kafka postgres mongo redis

infra-restart: ## Reiniciar solo infraestructura
	$(COMPOSE_DEV) restart kafka postgres mongo redis 