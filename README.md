# Offline-First ERP (Fully Disconnected Operation)

Bilingual (English / Arabic RTL) ERP that keeps working when the connection drops: the web app is an installable PWA that queues every change in a local IndexedDB outbox and syncs it to the server when connectivity returns. The server applies each queued operation exactly once, so a flaky network never double-books an invoice.

## What it does
- Products with SKU, pricing and live stock levels
- Customers and expenses
- Sales invoices (draft / posted / cancelled) with automatic totals, stock deduction on posting and stock restore on cancel
- Offline-first sync: client-minted UUIDs (`client_id`), an idempotent push endpoint keyed by `op_id`, ordered batch application, per-op results, and a pull endpoint with a server-time watermark
- Dashboard stats, sales report with CSV export, append-only audit log, sync operations monitor
- Token-authenticated REST API (23 automated backend tests)

## Stack
Django + DRF backend, Nuxt 3 PWA frontend (IndexedDB outbox + service worker), PostgreSQL (Neon in production), Redis cache, Docker, GitHub Actions CI (backend tests + frontend build + full-stack Docker smoke).

## Run locally
```bash
docker compose up --build
# backend http://localhost:8000  frontend http://localhost:3000
```

Backend tests:
```bash
cd backend && SECRET_KEY=test DEBUG=true ALLOWED_HOSTS='*' REDIS_URL=locmem://local python3 manage.py test
```

## Sync protocol
- `POST /api/v1/sync/push/` `{ops: [{op_id, entity, action, payload}]}` — each op applied at most once; one batch can create a customer and post its invoice in order, referencing rows by `client_id`.
- `GET /api/v1/sync/pull/?since=<iso>` — entities changed after the watermark plus `server_time` for the next watermark.
- `GET /api/v1/sync/status/` — applied / duplicate / error counts and recent operations.
