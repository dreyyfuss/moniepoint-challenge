from pydantic import BaseModel, RootModel


class MigrateResponse(BaseModel):
    files_processed: int
    rows_imported: int
    rows_skipped: int


class TopMerchantResponse(BaseModel):
    merchant_id: str | None
    total_volume: float


class MonthlyActiveMerchantsResponse(RootModel[dict[str, int]]):
    """Flat mapping of YYYY-MM month string to unique active merchant count."""


class ProductAdoptionResponse(RootModel[dict[str, int]]):
    """Flat mapping of product name to unique merchant count."""


class KycFunnelResponse(BaseModel):
    documents_submitted: int
    verifications_completed: int
    tier_upgrades: int


class FailureRateItem(BaseModel):
    product: str
    failure_rate: float


class FailureRatesResponse(RootModel[list[FailureRateItem]]):
    """List of per-product failure rates, sorted descending."""
