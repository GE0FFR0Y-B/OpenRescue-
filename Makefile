.PHONY: dev test build up down
dev: ; ./scripts/dev.sh
test: ; cd backend && python -m pytest -q && cd ../frontend && npm test
build: ; cd frontend && npm run build
up: ; docker compose up -d --build
down: ; docker compose down
