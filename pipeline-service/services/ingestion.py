import os
import asyncio
from datetime import date, datetime
from decimal import Decimal

import dlt
import httpx
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from models.customer import Customer

MOCK_SERVER_URL = os.getenv("MOCK_SERVER_URL", "http://mock-server:5000")
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:password@localhost:5432/customer_db"
)


async def fetch_all_customers() -> list[dict]:
    """Fetch all customers from the Flask mock server, handling pagination."""
    all_customers = []
    page = 1
    limit = 50

    async with httpx.AsyncClient(timeout=30.0) as client:
        while True:
            for attempt in range(3):
                try:
                    response = await client.get(
                        f"{MOCK_SERVER_URL}/api/customers",
                        params={"page": page, "limit": limit}
                    )
                    response.raise_for_status()
                    break
                except (httpx.ConnectError, httpx.ConnectTimeout):
                    if attempt == 2:
                        raise
                    await asyncio.sleep(2)

            data = response.json()

            customers = data.get("data", [])
            all_customers.extend(customers)

            total = data.get("total", 0)
            if page * limit >= total:
                break
            page += 1

    return all_customers


@dlt.resource(name="customers", write_disposition="merge", primary_key="customer_id")
def customers_resource(customers_data: list[dict]):
    """dlt resource that yields customer records for pipeline ingestion."""
    for customer in customers_data:
        yield customer


def run_dlt_pipeline(customers_data: list[dict]) -> int:
    """Run dlt against a staging table without altering the public API table."""
    pipeline = dlt.pipeline(
        pipeline_name="customer_ingestion",
        destination=dlt.destinations.postgres(DATABASE_URL),
        dataset_name="dlt_staging",
    )

    load_info = pipeline.run(
        customers_resource(customers_data),
        table_name="customers_raw",
    )

    load_info.raise_on_failed_jobs()
    return len(customers_data)


def upsert_customers(db: Session, customers: list[dict]) -> int:
    """Fallback: upsert customer records into PostgreSQL using SQLAlchemy."""
    if not customers:
        return 0

    records_processed = 0

    try:
        for customer in customers:
            dob = customer.get("date_of_birth")
            if dob:
                dob = date.fromisoformat(dob)

            created_at = customer.get("created_at")
            if created_at:
                created_at = datetime.fromisoformat(created_at)

            balance = customer.get("account_balance")
            if balance is not None:
                balance = Decimal(str(balance))

            values = {
                "customer_id": customer["customer_id"],
                "first_name": customer["first_name"],
                "last_name": customer["last_name"],
                "email": customer["email"],
                "phone": customer.get("phone"),
                "address": customer.get("address"),
                "date_of_birth": dob,
                "account_balance": balance,
                "created_at": created_at
            }

            stmt = insert(Customer).values(**values)
            stmt = stmt.on_conflict_do_update(
                index_elements=["customer_id"],
                set_={
                    "first_name": stmt.excluded.first_name,
                    "last_name": stmt.excluded.last_name,
                    "email": stmt.excluded.email,
                    "phone": stmt.excluded.phone,
                    "address": stmt.excluded.address,
                    "date_of_birth": stmt.excluded.date_of_birth,
                    "account_balance": stmt.excluded.account_balance,
                    "created_at": stmt.excluded.created_at
                }
            )
            db.execute(stmt)
            records_processed += 1

        db.commit()
    except Exception:
        db.rollback()
        raise

    return records_processed
