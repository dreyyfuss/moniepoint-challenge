from decimal import Decimal
from unittest.mock import MagicMock

from src.schemas.analytics import (
    FailureRateItem,
    FailureRatesResponse,
    KycFunnelResponse,
    MonthlyActiveMerchantsResponse,
    ProductAdoptionResponse,
    TopMerchantResponse,
)
from src.services.analytics_service import AnalyticsService


def _make_service(repo_mock: MagicMock) -> AnalyticsService:
    service = AnalyticsService.__new__(AnalyticsService)
    service.repository = repo_mock
    return service


class TestGetTopMerchant:
    def test_returns_merchant_with_highest_volume(self):
        repo = MagicMock()
        repo.get_top_merchant.return_value = {
            "merchant_id": "MRC-000123",
            "total_volume": Decimal("12345.6789"),
        }
        result = _make_service(repo).get_top_merchant()

        assert isinstance(result, TopMerchantResponse)
        assert result.merchant_id == "MRC-000123"
        assert result.total_volume == 12345.68

    def test_returns_null_when_no_data(self):
        repo = MagicMock()
        repo.get_top_merchant.return_value = None
        result = _make_service(repo).get_top_merchant()

        assert result.merchant_id is None
        assert result.total_volume == 0.0


class TestGetMonthlyActiveMerchants:
    def test_returns_month_to_count_mapping(self):
        repo = MagicMock()
        repo.get_monthly_active_merchants.return_value = [
            {"month": "2024-01", "count": 100},
            {"month": "2024-02", "count": 200},
        ]
        result = _make_service(repo).get_monthly_active_merchants()

        assert isinstance(result, MonthlyActiveMerchantsResponse)
        assert result.root == {"2024-01": 100, "2024-02": 200}

    def test_empty_data_returns_empty_dict(self):
        repo = MagicMock()
        repo.get_monthly_active_merchants.return_value = []
        result = _make_service(repo).get_monthly_active_merchants()

        assert result.root == {}


class TestGetProductAdoption:
    def test_returns_product_to_count_mapping(self):
        repo = MagicMock()
        repo.get_product_adoption.return_value = [
            {"product": "POS", "count": 500},
        ]
        result = _make_service(repo).get_product_adoption()

        assert isinstance(result, ProductAdoptionResponse)
        assert result.root == {"POS": 500}


class TestGetKycFunnel:
    def test_returns_funnel_stages(self):
        repo = MagicMock()
        repo.get_kyc_funnel.return_value = {
            "documents_submitted": 100,
            "verifications_completed": 80,
            "tier_upgrades": 50,
        }
        result = _make_service(repo).get_kyc_funnel()

        assert isinstance(result, KycFunnelResponse)
        assert result.documents_submitted == 100
        assert result.verifications_completed == 80
        assert result.tier_upgrades == 50


class TestGetFailureRates:
    def test_rounds_rate_to_one_decimal(self):
        repo = MagicMock()
        repo.get_failure_rates.return_value = [
            {"product": "POS", "failure_rate": Decimal("12.3456")},
        ]
        result = _make_service(repo).get_failure_rates()

        assert isinstance(result, FailureRatesResponse)
        assert result.root[0].failure_rate == 12.3

    def test_zero_failure_rate(self):
        repo = MagicMock()
        repo.get_failure_rates.return_value = [
            {"product": "POS", "failure_rate": Decimal("0")},
        ]
        result = _make_service(repo).get_failure_rates()

        assert result.root[0].failure_rate == 0.0

    def test_empty_data_returns_empty_list(self):
        repo = MagicMock()
        repo.get_failure_rates.return_value = []
        result = _make_service(repo).get_failure_rates()

        assert result.root == []
