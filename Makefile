.PHONY: up down reset logs ps

up:
	docker compose up -d --build

down:
	docker compose down -v

reset:
	./scenario reset

logs:
	docker compose logs --tail=100 -f api

ps:
	docker compose ps
