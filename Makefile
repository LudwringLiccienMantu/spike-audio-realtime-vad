SHELL := /bin/bash
VENV := .venv
PYTHON := $(VENV)/bin/python
UVICORN := $(VENV)/bin/uvicorn
FLET := $(VENV)/bin/flet
SERVER := server:app

BACKEND_PORT := 8000
FRONTEND_PORT := 5500
FLET_PORT := 8550

activate:
	source .venv/bin/activate

# Backend - Servidor WebSocket FastAPI
backend:
	source $(VENV)/bin/activate && $(UVICORN) $(SERVER) --host 0.0.0.0 --port $(BACKEND_PORT) --reload

# Frontend HTML clásico
frontend-html:
	source $(VENV)/bin/activate && $(PYTHON) http_server.py

# Frontend Flet - Aplicación de escritorio
frontend-flet:
	source $(VENV)/bin/activate && $(PYTHON) flet_app/main.py

# Frontend Flet - Aplicación web
frontend-flet-web:
	source $(VENV)/bin/activate && $(FLET) run flet_app/main.py --web --port $(FLET_PORT)

# Ejecutar backend + frontend HTML
run-html:
	source $(VENV)/bin/activate && $(UVICORN) $(SERVER) --host 0.0.0.0 --port $(BACKEND_PORT) --reload & \
	$(PYTHON) http_server.py

# Ejecutar backend + frontend Flet (escritorio)
run-flet:
	source $(VENV)/bin/activate && $(UVICORN) $(SERVER) --host 0.0.0.0 --port $(BACKEND_PORT) --reload & \
	sleep 2 && $(PYTHON) flet_app/main.py

# Ejecutar backend + frontend Flet (web)
run-flet-web:
	source $(VENV)/bin/activate && $(UVICORN) $(SERVER) --host 0.0.0.0 --port $(BACKEND_PORT) --reload & \
	sleep 2 && $(FLET) run flet_app/main.py --web --port $(FLET_PORT)

# Alias para compatibilidad
run: run-flet

help:
	@echo "=== Comandos disponibles ==="
	@echo ""
	@echo "Backend:"
	@echo "  make backend         -> Levanta FastAPI en http://localhost:$(BACKEND_PORT)"
	@echo ""
	@echo "Frontend HTML (original):"
	@echo "  make frontend-html   -> Sirve index.html en http://localhost:$(FRONTEND_PORT)"
	@echo "  make run-html        -> Backend + Frontend HTML"
	@echo ""
	@echo "Frontend Flet (nuevo):"
	@echo "  make frontend-flet      -> App Flet de escritorio"
	@echo "  make frontend-flet-web  -> App Flet web en http://localhost:$(FLET_PORT)"
	@echo "  make run-flet           -> Backend + Flet escritorio"
	@echo "  make run-flet-web       -> Backend + Flet web"
	@echo ""
	@echo "Utilidades:"
	@echo "  make activate        -> Muestra cómo activar el entorno virtual"
