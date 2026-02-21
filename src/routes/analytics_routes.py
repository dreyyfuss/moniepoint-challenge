from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.database import get_db
from src.schemas.analytics import (
    FailureRatesResponse,
    KycFunnelResponse,
    MigrateResponse,
    MonthlyActiveMerchantsResponse,
    ProductAdoptionResponse,
    TopMerchantResponse,
)
from src.services.analytics_service import AnalyticsService
from src.services.import_service import import_csv_data

router = APIRouter(prefix="/analytics")


@router.post("/migrate", response_model=MigrateResponse)
async def migrate() -> MigrateResponse:
    """Import CSV data from the data/ directory into the database."""
    return await import_csv_data()


@router.get("/top-merchant", response_model=TopMerchantResponse)
def top_merchant(db: Session = Depends(get_db)) -> TopMerchantResponse:
    service = AnalyticsService(db)
    return service.get_top_merchant()


@router.get("/monthly-active-merchants", response_model=MonthlyActiveMerchantsResponse)
def monthly_active_merchants(db: Session = Depends(get_db)) -> MonthlyActiveMerchantsResponse:
    service = AnalyticsService(db)
    return service.get_monthly_active_merchants()


@router.get("/product-adoption", response_model=ProductAdoptionResponse)
def product_adoption(db: Session = Depends(get_db)) -> ProductAdoptionResponse:
    service = AnalyticsService(db)
    return service.get_product_adoption()


@router.get("/kyc-funnel", response_model=KycFunnelResponse)
def kyc_funnel(db: Session = Depends(get_db)) -> KycFunnelResponse:
    service = AnalyticsService(db)
    return service.get_kyc_funnel()


@router.get("/failure-rates", response_model=FailureRatesResponse)
def failure_rates(db: Session = Depends(get_db)) -> FailureRatesResponse:
    service = AnalyticsService(db)
    return service.get_failure_rates()
