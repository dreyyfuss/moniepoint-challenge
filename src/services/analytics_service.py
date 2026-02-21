from decimal import Decimal

from sqlalchemy.orm import Session

from src.repositories.activity_repository import ActivityRepository
from src.schemas.analytics import (
    FailureRateItem,
    FailureRatesResponse,
    KycFunnelResponse,
    MonthlyActiveMerchantsResponse,
    ProductAdoptionResponse,
    TopMerchantResponse,
)


class AnalyticsService:
    def __init__(self, db: Session):
        self.repository = ActivityRepository(db)

    def get_top_merchant(self) -> TopMerchantResponse:
        result = self.repository.get_top_merchant()
        if result is None:
            return TopMerchantResponse(merchant_id=None, total_volume=0.0)
        return TopMerchantResponse(
            merchant_id=result["merchant_id"],
            total_volume=float(round(Decimal(str(result["total_volume"])), 2)),
        )

    def get_monthly_active_merchants(self) -> MonthlyActiveMerchantsResponse:
        rows = self.repository.get_monthly_active_merchants()
        return MonthlyActiveMerchantsResponse(
            {r["month"]: r["count"] for r in rows}
        )

    def get_product_adoption(self) -> ProductAdoptionResponse:
        rows = self.repository.get_product_adoption()
        return ProductAdoptionResponse(
            {r["product"]: r["count"] for r in rows}
        )

    def get_kyc_funnel(self) -> KycFunnelResponse:
        data = self.repository.get_kyc_funnel()
        return KycFunnelResponse(**data)

    def get_failure_rates(self) -> FailureRatesResponse:
        rows = self.repository.get_failure_rates()
        items = [
            FailureRateItem(
                product=r["product"],
                failure_rate=float(round(Decimal(str(r["failure_rate"])), 1)),
            )
            for r in rows
        ]
        return FailureRatesResponse(items)
