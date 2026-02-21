import uuid
from datetime import datetime
from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.database import Base
from src.models.activity import Activity
from src.repositories.activity_repository import ActivityRepository


@pytest.fixture
def db():
    """Create an in-memory SQLite database for testing."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)()
    yield session
    session.close()


def _make_activity(**overrides) -> Activity:
    defaults = {
        "event_id": uuid.uuid4(),
        "merchant_id": "MRC-000001",
        "event_timestamp": datetime(2024, 1, 15, 10, 0),
        "product": "POS",
        "event_type": "CARD_TRANSACTION",
        "amount": Decimal("100.00"),
        "status": "SUCCESS",
        "channel": "POS",
        "region": "LAGOS",
        "merchant_tier": "VERIFIED",
    }
    defaults.update(overrides)
    return Activity(**defaults)


class TestGetTopMerchant:
    def test_returns_merchant_with_highest_volume(self, db):
        db.add_all([
            _make_activity(merchant_id="MRC-A", amount=Decimal("300")),
            _make_activity(merchant_id="MRC-A", amount=Decimal("200")),
            _make_activity(merchant_id="MRC-B", amount=Decimal("400")),
        ])
        db.commit()

        result = ActivityRepository(db).get_top_merchant()
        assert result["merchant_id"] == "MRC-A"
        assert result["total_volume"] == Decimal("500")

    def test_ignores_non_success_transactions(self, db):
        db.add_all([
            _make_activity(merchant_id="MRC-A", amount=Decimal("100")),
            _make_activity(merchant_id="MRC-B", amount=Decimal("999"), status="FAILED"),
        ])
        db.commit()

        result = ActivityRepository(db).get_top_merchant()
        assert result["merchant_id"] == "MRC-A"

    def test_empty_table_returns_none(self, db):
        assert ActivityRepository(db).get_top_merchant() is None


class TestGetKycFunnel:
    def test_counts_distinct_merchants_per_stage(self, db):
        db.add_all([
            _make_activity(product="KYC", event_type="DOCUMENT_SUBMITTED", merchant_id="MRC-A"),
            _make_activity(product="KYC", event_type="DOCUMENT_SUBMITTED", merchant_id="MRC-A"),
            _make_activity(product="KYC", event_type="DOCUMENT_SUBMITTED", merchant_id="MRC-B"),
            _make_activity(product="KYC", event_type="VERIFICATION_COMPLETED", merchant_id="MRC-A"),
        ])
        db.commit()

        result = ActivityRepository(db).get_kyc_funnel()
        assert result["documents_submitted"] == 2
        assert result["verifications_completed"] == 1
        assert result["tier_upgrades"] == 0

    def test_ignores_failed_kyc_events(self, db):
        db.add_all([
            _make_activity(product="KYC", event_type="DOCUMENT_SUBMITTED", status="FAILED"),
        ])
        db.commit()

        result = ActivityRepository(db).get_kyc_funnel()
        assert result["documents_submitted"] == 0


class TestGetFailureRates:
    def test_calculates_rate_correctly(self, db):
        db.add_all([
            _make_activity(product="POS", status="SUCCESS"),
            _make_activity(product="POS", status="SUCCESS"),
            _make_activity(product="POS", status="SUCCESS"),
            _make_activity(product="POS", status="FAILED"),
        ])
        db.commit()

        result = ActivityRepository(db).get_failure_rates()
        assert len(result) == 1
        assert result[0]["product"] == "POS"
        assert pytest.approx(result[0]["failure_rate"], abs=0.1) == 25.0

    def test_excludes_pending_from_calculation(self, db):
        db.add_all([
            _make_activity(product="POS", status="SUCCESS"),
            _make_activity(product="POS", status="FAILED"),
            _make_activity(product="POS", status="PENDING"),
        ])
        db.commit()

        result = ActivityRepository(db).get_failure_rates()
        assert pytest.approx(result[0]["failure_rate"], abs=0.1) == 50.0

    def test_no_division_by_zero_with_empty_data(self, db):
        """Ensure no crash when there are no SUCCESS or FAILED rows at all."""
        result = ActivityRepository(db).get_failure_rates()
        assert result == []

    def test_no_division_by_zero_with_only_pending(self, db):
        """Products with only PENDING events should not appear in failure rates."""
        db.add(_make_activity(product="POS", status="PENDING"))
        db.commit()

        result = ActivityRepository(db).get_failure_rates()
        assert result == []
