# Customer Data Pipeline

A data pipeline with 3 Docker services that ingests customer data from a mock Flask API into PostgreSQL via a FastAPI ingestion service.

## Architecture

```
Flask (JSON) → FastAPI (Ingest) → PostgreSQL → API Response
```

- **Flask Mock Server** (port 5000) - Serves customer data from a JSON file
- **FastAPI Pipeline Service** (port 8000) - Ingests data and provides query endpoints
- **PostgreSQL** (port 5432) - Persistent data storage

## Prerequisites

- Docker Desktop (running)
- Docker Compose

## Quick Start

```bash
# Start all services
docker-compose up -d

# Wait a few seconds for services to initialize, then test:

# 1. Health check - Flask
curl http://localhost:5000/api/health

# 2. Get customers from Flask (paginated)
curl "http://localhost:5000/api/customers?page=1&limit=5"

# 3. Get single customer from Flask
curl http://localhost:5000/api/customers/CUST001

# 4. Ingest data from Flask into PostgreSQL
curl -X POST http://localhost:8000/api/ingest

# 5. Get customers from PostgreSQL via FastAPI
curl "http://localhost:8000/api/customers?page=1&limit=5"

# 6. Get single customer from FastAPI
curl http://localhost:8000/api/customers/CUST001
```

## API Endpoints

### Flask Mock Server (port 5000)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/health` | GET | Health check |
| `/api/customers` | GET | Paginated customer list (`page`, `limit` params) |
| `/api/customers/{id}` | GET | Single customer by ID |

### FastAPI Pipeline Service (port 8000)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/health` | GET | Health check |
| `/api/ingest` | POST | Fetch all data from Flask and upsert into PostgreSQL |
| `/api/customers` | GET | Paginated customer list from database |
| `/api/customers/{id}` | GET | Single customer by ID from database |

## Project Structure

```
project-root/
├── docker-compose.yml
├── README.md
├── mock-server/
│   ├── app.py
│   ├── data/customers.json
│   ├── Dockerfile
│   └── requirements.txt
└── pipeline-service/
    ├── main.py
    ├── models/customer.py
    ├── services/ingestion.py
    ├── database.py
    ├── Dockerfile
    └── requirements.txt
```

## Stopping Services

```bash
docker-compose down
```

To also remove the database volume:

```bash
docker-compose down -v
```
