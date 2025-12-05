SHELL := /bin/bash
VENV := .venv
PYTHON := $(VENV)/bin/python
UVICORN := $(VENV)/bin/uvicorn
SERVER := server:app

BACKEND_PORT := 8000
FRONTEND_PORT := 5500

activate:
	source .venv/bin/activate

backend: activate
	source $(VENV)/bin/activate && $(UVICORN) $(SERVER) --host 0.0.0.0 --port $(BACKEND_PORT) --reload

frontend: activate
	source $(VENV)/bin/activate && $(PYTHON) http_server.py

run: activate
	source $(VENV)/bin/activate && $(UVICORN) $(SERVER) --host 0.0.0.0 --port $(BACKEND_PORT) --reload & \
	$(PYTHON) http_server.py

help:
	@echo "make activate  -> Muestra cómo activar el entorno virtual"
	@echo "make backend   -> Levanta FastAPI en http://localhost:8000"
	@echo "make frontend  -> Sirve index.html en http://localhost:5500"
	@echo "make run       -> Inicia backend + frontend al mismo tiempo"
