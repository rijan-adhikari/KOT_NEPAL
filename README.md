# KOT_NEPAL

**LAN-first Kitchen Order Ticket and Kitchen Display System for restaurants in Nepal.**

KOT_NEPAL is an independent product. Royal Skye is used only as a functional reference; this repository has its own codebase, database, deployment and credentials.

## Product principles
- LAN-first: the restaurant server and client devices communicate over the local network.
- Multi-restaurant-ready: every business record is scoped to a restaurant.
- Configurable stations: kitchen, bar and restaurant-defined preparation stations.
- Live KOT updates over WebSockets, with REST APIs as the source of truth.
- No dependency on Royal Skye production systems or data.

## Initial architecture
- `backend/`: FastAPI service, SQLAlchemy models and PostgreSQL.
- `frontend/`: React + TypeScript kitchen/order interface (scaffold next).
- `docker-compose.yml`: local LAN server stack.
- PostgreSQL runs on the restaurant server; client devices connect to the server's LAN IP.

## Run the API locally
1. Install Docker and Docker Compose.
2. Copy `.env.example` to `.env` and change the credentials.
3. Run `docker compose up --build`.
4. API docs: `http://localhost:8000/docs`.
5. Health: `http://localhost:8000/health`.

For LAN access, open TCP port 8000 only on the trusted restaurant network and use the server's private IP. Do not expose the development API directly to the public internet.

## Current scope
Foundation milestone: API health, restaurant/station/order/KOT data model, KOT creation and status workflow, WebSocket notifications, and a Docker-based local server. Authentication, role permissions, frontend, migrations, printer integration and production hardening are subsequent milestones.

## Reference workflow
Royal Skye's existing order/KOT flow informed the concepts of orders, stations, KOT tickets, item notes, and ticket statuses. No Royal Skye database connection or production credentials are used here.
