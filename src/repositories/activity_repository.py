from psycopg2.extras import execute_values
from sqlalchemy import case, func, text
from sqlalchemy.orm import Session

from src.database import engine
from src.models.activity import Activity

INSERT_TEMPLATE = """
    INSERT INTO activities
        (event_id, merchant_id, event_timestamp, product, event_type,
         amount, status, channel, region, merchant_tier)
    VALUES %s
    ON CONFLICT (event_id) DO NOTHING
"""

_COLUMNS = (
    "event_id", "merchant_id", "event_timestamp", "product", "event_type",
    "amount", "status", "channel", "region", "merchant_tier",
)


class ActivityRepository:
    def __init__(self, db: Session):
        self.db = db

    @staticmethod
    def bulk_insert(rows: list[dict]) -> None:
        """Insert rows into the activities table, ignoring duplicate event_ids."""
        raw_conn = engine.raw_connection()
        try:
            with raw_conn.cursor() as cur:
                execute_values(
                    cur,
                    INSERT_TEMPLATE,
                    [tuple(r[c] for c in _COLUMNS) for r in rows],
                    page_size=len(rows),
                )
            raw_conn.commit()
        finally:
            raw_conn.close()

    def get_top_merchant(self) -> dict | None:
        """Return merchant_id and total successful transaction amount."""
        row = (
            self.db.query(
                Activity.merchant_id,
                func.sum(Activity.amount).label("total_volume"),
            )
            .filter(Activity.status == "SUCCESS")
            .group_by(Activity.merchant_id)
            .order_by(func.sum(Activity.amount).desc())
            .first()
        )
        if row is None:
            return None
        return {"merchant_id": row.merchant_id, "total_volume": row.total_volume}

    def get_monthly_active_merchants(self) -> list[dict]:
        """Return unique merchant count per month for successful events."""
        rows = (
            self.db.query(
                func.to_char(Activity.event_timestamp, "YYYY-MM").label("month"),
                func.count(func.distinct(Activity.merchant_id)).label("count"),
            )
            .filter(Activity.status == "SUCCESS")
            .group_by(text("1"))
            .order_by(text("1"))
            .all()
        )
        return [{"month": r.month, "count": r.count} for r in rows]

    def get_product_adoption(self) -> list[dict]:
        """Return unique merchant count per product, sorted descending."""
        rows = (
            self.db.query(
                Activity.product,
                func.count(func.distinct(Activity.merchant_id)).label("count"),
            )
            .group_by(Activity.product)
            .order_by(func.count(func.distinct(Activity.merchant_id)).desc())
            .all()
        )
        return [{"product": r.product, "count": r.count} for r in rows]

    def get_kyc_funnel(self) -> dict:
        """Return unique merchant counts for each KYC stage (successful only)."""
        rows = (
            self.db.query(
                Activity.event_type,
                func.count(func.distinct(Activity.merchant_id)).label("count"),
            )
            .filter(
                Activity.product == "KYC",
                Activity.status == "SUCCESS",
                Activity.event_type.in_(
                    ["DOCUMENT_SUBMITTED", "VERIFICATION_COMPLETED", "TIER_UPGRADE"]
                ),
            )
            .group_by(Activity.event_type)
            .all()
        )
        counts = {r.event_type: r.count for r in rows}
        return {
            "documents_submitted": counts.get("DOCUMENT_SUBMITTED", 0),
            "verifications_completed": counts.get("VERIFICATION_COMPLETED", 0),
            "tier_upgrades": counts.get("TIER_UPGRADE", 0),
        }

    def get_failure_rates(self) -> list[dict]:
        """Return failure rate per product, sorted descending by rate."""
        total = func.count(
            case((Activity.status.in_(["SUCCESS", "FAILED"]), 1))
        )
        failed = func.count(
            case((Activity.status == "FAILED", 1))
        )
        rate = case((total > 0, failed * 100.0 / total), else_=0.0)
        rows = (
            self.db.query(
                Activity.product,
                rate.label("failure_rate"),
            )
            .filter(Activity.status.in_(["SUCCESS", "FAILED"]))
            .group_by(Activity.product)
            .order_by(rate.desc())
            .all()
        )
        return [
            {"product": r.product, "failure_rate": r.failure_rate}
            for r in rows
        ]
