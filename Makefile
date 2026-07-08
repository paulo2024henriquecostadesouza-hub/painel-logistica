.PHONY: up down build shell migrate makemigrations createsuperuser test logs setup

up:
	docker compose up -d

down:
	docker compose down

build:
	docker compose up --build

shell:
	docker compose exec web python manage.py shell

migrate:
	docker compose exec web python manage.py migrate --noinput

makemigrations:
	docker compose exec web python manage.py makemigrations

createsuperuser:
	docker compose exec web python manage.py createsuperuser

test:
	docker compose exec web pytest -v

test-fast:
	docker compose exec web pytest -x -q

logs:
	docker compose logs -f web

worker-logs:
	docker compose logs -f celery_worker celery_beat

static:
	docker compose exec web python manage.py collectstatic --noinput

# Sobe, migra e cria dados de desenvolvimento em um só comando
setup:
	docker compose up -d
	sleep 5
	docker compose exec web python manage.py migrate --noinput
	docker compose exec web python manage.py setup_dev
	@echo ""
	@echo "=== Pronto! Acesse http://localhost:8000 ==="
	@echo "=== Admin: admin@logistica.com / admin123 ==="
	@echo "=== Cliente: cliente@teste.com / teste123 ==="
