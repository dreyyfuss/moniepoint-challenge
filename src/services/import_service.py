import asyncio
import csv
import logging
import re
import uuid
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from src.repositories.activity_repository import ActivityRepository
from src.schemas.analytics import MigrateResponse

logger = logging.getLogger(__name__)

DATA_DIR = Path("data")
BATCH_SIZE = 10000

VALID_PRODUCTS = {"POS", "AIRTIME", "BILLS", "CARD_PAYMENT", "SAVINGS", "MONIEBOOK", "KYC"}
VALID_STATUSES = {"SUCCESS", "FAILED", "PENDING"}
VALID_CHANNELS = {"POS", "APP", "USSD", "WEB", "OFFLINE"}
VALID_TIERS = {"STARTER", "VERIFIED", "PREMIUM"}

FILENAME_DATE_RE = re.compile(r"activities_(\d{4})(\d{2})(\d{2})\.csv$")


def _parse_date_from_filename(filepath: str) -> datetime | None:
    match = FILENAME_DATE_RE.search(filepath)
    if not match:
        return None
    try:
        return datetime(int(match.group(1)), int(match.group(2)), int(match.group(3)))
    except ValueError:
        return None


def _parse_amount(raw: str) -> Decimal:
    try:
        return Decimal(raw) if raw else Decimal("0")
    except InvalidOperation:
        return Decimal("0")


def _parse_timestamp(raw: str, fallback: datetime | None) -> datetime | None:
    if raw:
        try:
            return datetime.fromisoformat(raw)
        except ValueError:
            return None
    return fallback


def _parse_row(row: dict[str, str], fallback_date: datetime | None) -> dict | None:
    """Validate and clean a single CSV row. Returns None if the row is invalid."""
    event_id_raw = row.get("event_id", "").strip()
    merchant_id = row.get("merchant_id", "").strip()
    product = row.get("product", "").strip().upper()
    event_type = row.get("event_type", "").strip()
    status = row.get("status", "").strip().upper()
    channel = row.get("channel", "").strip().upper()
    region = row.get("region", "").strip()
    merchant_tier = row.get("merchant_tier", "").strip().upper()

    try:
        event_id = str(uuid.UUID(event_id_raw))
    except ValueError:
        return None

    timestamp = _parse_timestamp(row.get("event_timestamp", "").strip(), fallback_date)

    if not merchant_id or not event_type or not region or timestamp is None:
        return None
    if product not in VALID_PRODUCTS:
        return None
    if status not in VALID_STATUSES:
        return None
    if channel not in VALID_CHANNELS:
        return None
    if merchant_tier not in VALID_TIERS:
        return None

    return {
        "event_id": event_id,
        "merchant_id": merchant_id,
        "event_timestamp": timestamp,
        "product": product,
        "event_type": event_type,
        "amount": _parse_amount(row.get("amount", "").strip()),
        "status": status,
        "channel": channel,
        "region": region,
        "merchant_tier": merchant_tier,
    }


def _process_file(filepath: Path) -> tuple[int, int]:
    """Parse and import a single CSV file. Returns (imported, skipped) counts."""
    fallback_date = _parse_date_from_filename(str(filepath))
    batch: list[dict] = []
    imported = 0
    skipped = 0

    with open(filepath, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            parsed = _parse_row(row, fallback_date)
            if parsed is None:
                skipped += 1
                continue
            batch.append(parsed)

            if len(batch) >= BATCH_SIZE:
                ActivityRepository.bulk_insert(batch)
                imported += len(batch)
                batch = []

    if batch:
        ActivityRepository.bulk_insert(batch)
        imported += len(batch)

    logger.info("Imported %s (%d rows, skipped %d)", filepath.name, imported, skipped)
    return imported, skipped


async def import_csv_data() -> MigrateResponse:
    """Import all CSV files concurrently from the data directory into the database."""
    csv_files = sorted(DATA_DIR.glob("activities_*.csv"))
    if not csv_files:
        return MigrateResponse(files_processed=0, rows_imported=0, rows_skipped=0)

    results = await asyncio.gather(
        *(asyncio.to_thread(_process_file, filepath) for filepath in csv_files)
    )

    total_imported = sum(imported for imported, _ in results)
    total_skipped = sum(skipped for _, skipped in results)

    return MigrateResponse(
        files_processed=len(csv_files),
        rows_imported=total_imported,
        rows_skipped=total_skipped,
    )
