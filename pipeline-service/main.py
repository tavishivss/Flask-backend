import logging

from fastapi import FastAPI, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from database import engine, get_db, Base
from models.customer import Customer
from services.ingestion import (
    fetch_all_customers,
    run_dlt_pipeline,
    upsert_customers,
)

app = FastAPI(title="Data Pipeline Service", version="1.0.0")
logger = logging.getLogger(__name__)


@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)


@app.get("/api/health")
def health_check():
    return {"status": "healthy", "service": "pipeline-service"}


@app.post("/api/ingest")
async def ingest_data(db: Session = Depends(get_db)):
    try:
        customers = await fetch_all_customers()

        try:
            run_dlt_pipeline(customers)
        except Exception:
            logger.warning("dlt staging pipeline failed; continuing with SQLAlchemy upsert", exc_info=True)

        records_processed = upsert_customers(db, customers)

        return {
            "status": "success",
            "records_processed": records_processed
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {str(e)}")


@app.get("/api/customers")
def get_customers(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db)
):
    total = db.query(Customer).count()
    offset = (page - 1) * limit
    customers = (
        db.query(Customer)
        .order_by(Customer.customer_id)
        .offset(offset)
        .limit(limit)
        .all()
    )

    return {
        "data": [c.to_dict() for c in customers],
        "total": total,
        "page": page,
        "limit": limit
    }


@app.get("/api/customers/{customer_id}")
def get_customer(customer_id: str, db: Session = Depends(get_db)):
    customer = db.query(Customer).filter(
        Customer.customer_id == customer_id
    ).first()

    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")

    return {"data": customer.to_dict()}
