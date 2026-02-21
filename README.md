# Moniepoint Analytics API

Hi, my name is Anthony Alikah and welcome to my solution to the Moniepoint Code Challenge - DreamDev 2026.

This is a REST API that ingests merchant activity data from CSV files and exposes analytics endpoints for querying transaction patterns, product adoption, KYC funnels, and failure rates. Built with **FastAPI** and **PostgreSQL**, fully containerized with Docker.

## Prerequisites

- [Docker](https://docs.docker.com/get-docker/) and [Docker Compose](https://docs.docker.com/compose/install/)

## Setup & Run

1. **Clone the repository:**
   ```bash
   git clone https://github.com/dreyyfuss/moniepoint-challenge.git
   cd moniepoint-challenge
   ```

2. **Add CSV data files:**
   Place the `activities_YYYYMMDD.csv` files in the `data/` directory.

3. **Start the application:**
   ```bash
   docker compose up --build
   ```
   This starts PostgreSQL and launches the API on port **8080**.

4. **Migrate the data:**
   Once the application is running, trigger the CSV import by calling the migrate endpoint:
   ```bash
   curl -X POST http://localhost:8080/analytics/migrate
   ```
   This reads all CSV files from `data/`, validates each row, and inserts them into PostgreSQL. The response shows how many files were processed, rows imported, and rows skipped:
   ```json
   {"files_processed": 30, "rows_imported": 2910, "rows_skipped": 90}
   ```
   The endpoint is idempotent — calling it again will not create duplicate records.

5. **Explore the API:**
   Open the interactive Swagger docs at **http://localhost:8080/docs** to browse all endpoints, view request/response schemas, and send test requests directly from your browser.

   Or query the endpoints with curl:
   ```bash
   curl http://localhost:8080/analytics/top-merchant
   curl http://localhost:8080/analytics/monthly-active-merchants
   curl http://localhost:8080/analytics/product-adoption
   curl http://localhost:8080/analytics/kyc-funnel
   curl http://localhost:8080/analytics/failure-rates
   ```

6. **Stop the application:**
   ```bash
   docker compose down
   ```

## Project Structure

```
src/
├── main.py                          # FastAPI app and startup logic
├── database.py                      # Database connection and session
├── models/
│   └── activity.py                  # SQLAlchemy model
├── schemas/
│   └── analytics.py                 # Pydantic request/response models (DTOs)
├── repositories/
│   └── activity_repository.py       # Database queries
├── services/
│   ├── analytics_service.py         # Analytics business logic
│   └── import_service.py            # CSV file parsing and import
└── routes/
    └── analytics_routes.py          # API endpoint definitions (Controllers)
```

## API Endpoints

All endpoints have typed Pydantic response models. See the full schemas at `/docs`.

| Endpoint | Response Model | Description |
|---|---|---|
| `POST /analytics/migrate` | `MigrateResponse` | Import CSV files from `data/` into the database |
| `GET /analytics/top-merchant` | `TopMerchantResponse` | Merchant with highest total successful transaction volume |
| `GET /analytics/monthly-active-merchants` | `MonthlyActiveMerchantsResponse` | Unique merchants with at least one successful event per month |
| `GET /analytics/product-adoption` | `ProductAdoptionResponse` | Unique merchant count per product, sorted descending |
| `GET /analytics/kyc-funnel` | `KycFunnelResponse` | KYC conversion funnel (successful events only) |
| `GET /analytics/failure-rates` | `FailureRatesResponse` | Failure rate per product, sorted descending |

### Response Examples

**`POST /analytics/migrate`**
```json
{"files_processed": 30, "rows_imported": 2910, "rows_skipped": 90}
```

**`GET /analytics/top-merchant`**
```json
{"merchant_id": "MRC-123456", "total_volume": 125450.75}
```

**`GET /analytics/monthly-active-merchants`**
```json
{"2024-01": 1250, "2024-02": 1380}
```

**`GET /analytics/product-adoption`**
```json
{"POS": 2850, "CARD_PAYMENT": 2400, "BILLS": 1950}
```

**`GET /analytics/kyc-funnel`**
```json
{"documents_submitted": 850, "verifications_completed": 720, "tier_upgrades": 580}
```

**`GET /analytics/failure-rates`**
```json
[{"product": "CARD_PAYMENT", "failure_rate": 12.5}, {"product": "BILLS", "failure_rate": 8.3}]
```

## Testing

Run the unit tests:

```bash
docker compose run --rm -v $(pwd)/tests:/app/tests api python -m pytest tests/ -v
```

## Assumptions

- **Malformed rows are skipped:** Rows with invalid UUIDs, missing required fields, unknown product/status/channel/tier values, or unparseable timestamps are dropped during import.
- **Missing timestamps use filename date:** If `event_timestamp` is empty, the date is inferred from the filename (e.g. `activities_20240101.csv` → `2024-01-01 00:00:00`).
- **Amount defaults to 0:** If the amount field is missing or unparseable, it defaults to 0 rather than skipping the row.
- **Duplicate event IDs are ignored:** If the same `event_id` appears in multiple files, only the first occurrence is kept. The migrate endpoint is safe to call multiple times.
- **"All products" for top merchant:** The top merchant endpoint sums successful transaction amounts across every product type, including non-monetary products (which have amount=0).
- **Product adoption counts all statuses:** A merchant is counted as having adopted a product if they have any event for that product, regardless of status.
- **Monthly active merchants require SUCCESS:** Only merchants with at least one successful event in a given month are counted.
- **Failure rate excludes PENDING:** As specified, failure rate = FAILED / (SUCCESS + FAILED) x 100.

## Tech Stack

- Python 3.11
- FastAPI
- SQLAlchemy
- PostgreSQL 16
- Docker & Docker Compose
