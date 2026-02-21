import csv
import os
import tempfile
from datetime import datetime
from decimal import Decimal
from unittest.mock import patch

import pytest

from src.services.import_service import (
    _parse_amount,
    _parse_date_from_filename,
    _parse_row,
    _parse_timestamp,
    import_csv_data,
)


VALID_ROW = {
    "event_id": "8a380d57-6b3d-40e1-b505-aeb1d462cac3",
    "merchant_id": "MRC-000123",
    "event_timestamp": "2024-01-15T10:30:00",
    "product": "POS",
    "event_type": "CARD_TRANSACTION",
    "amount": "500.00",
    "status": "SUCCESS",
    "channel": "POS",
    "region": "LAGOS",
    "merchant_tier": "VERIFIED",
}


class TestParseDateFromFilename:
    def test_valid_filename(self):
        assert _parse_date_from_filename("activities_20240115.csv") == datetime(2024, 1, 15)

    def test_invalid_filename(self):
        assert _parse_date_from_filename("random.csv") is None

    def test_invalid_date_in_filename(self):
        assert _parse_date_from_filename("activities_20241345.csv") is None


class TestParseTimestamp:
    def test_valid_iso_timestamp(self):
        assert _parse_timestamp("2024-01-15T10:30:00", None) == datetime(2024, 1, 15, 10, 30)

    def test_empty_uses_fallback(self):
        fallback = datetime(2024, 1, 15)
        assert _parse_timestamp("", fallback) == fallback

    def test_empty_without_fallback_returns_none(self):
        assert _parse_timestamp("", None) is None

    def test_garbage_timestamp_returns_none(self):
        assert _parse_timestamp("not-a-date", None) is None


class TestParseAmount:
    def test_valid_amount(self):
        assert _parse_amount("500.00") == Decimal("500.00")

    def test_empty_defaults_to_zero(self):
        assert _parse_amount("") == Decimal("0")

    def test_invalid_defaults_to_zero(self):
        assert _parse_amount("INVALID") == Decimal("0")


class TestParseRow:
    def test_valid_row_is_parsed(self):
        result = _parse_row(VALID_ROW, None)
        assert result is not None
        assert result["merchant_id"] == "MRC-000123"
        assert result["amount"] == Decimal("500.00")

    def test_invalid_uuid_skipped(self):
        row = {**VALID_ROW, "event_id": "not-a-uuid"}
        assert _parse_row(row, None) is None

    def test_empty_merchant_id_skipped(self):
        row = {**VALID_ROW, "merchant_id": ""}
        assert _parse_row(row, None) is None

    def test_empty_timestamp_uses_fallback(self):
        row = {**VALID_ROW, "event_timestamp": ""}
        fallback = datetime(2024, 1, 1)
        result = _parse_row(row, fallback)
        assert result is not None
        assert result["event_timestamp"] == fallback

    def test_empty_timestamp_no_fallback_skipped(self):
        row = {**VALID_ROW, "event_timestamp": ""}
        assert _parse_row(row, None) is None

    def test_invalid_product_skipped(self):
        row = {**VALID_ROW, "product": "UNKNOWN"}
        assert _parse_row(row, None) is None

    def test_invalid_status_skipped(self):
        row = {**VALID_ROW, "status": "CANCELLED"}
        assert _parse_row(row, None) is None

    def test_invalid_channel_skipped(self):
        row = {**VALID_ROW, "channel": "SMOKE_SIGNAL"}
        assert _parse_row(row, None) is None

    def test_invalid_tier_skipped(self):
        row = {**VALID_ROW, "merchant_tier": "GOLD"}
        assert _parse_row(row, None) is None

    def test_empty_region_skipped(self):
        row = {**VALID_ROW, "region": ""}
        assert _parse_row(row, None) is None

    def test_invalid_amount_defaults_to_zero(self):
        row = {**VALID_ROW, "amount": "INVALID"}
        result = _parse_row(row, None)
        assert result is not None
        assert result["amount"] == Decimal("0")


class TestImportCsvData:
    def _write_csv(self, dir_path: str, filename: str, rows: list[dict]) -> None:
        filepath = os.path.join(dir_path, filename)
        with open(filepath, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(VALID_ROW.keys()))
            writer.writeheader()
            writer.writerows(rows)

    @patch("src.services.import_service.ActivityRepository")
    @patch("src.services.import_service.DATA_DIR")
    @pytest.mark.asyncio
    async def test_imports_valid_rows_and_skips_bad(self, mock_data_dir, mock_repo, tmp_path):
        mock_data_dir.__class__ = type(tmp_path)
        mock_data_dir.glob = tmp_path.glob

        bad_row = {**VALID_ROW, "event_id": "bad-uuid"}
        self._write_csv(str(tmp_path), "activities_20240101.csv", [VALID_ROW, bad_row])

        result = await import_csv_data()

        assert result.files_processed == 1
        assert result.rows_imported == 1
        assert result.rows_skipped == 1
        mock_repo.bulk_insert.assert_called_once()

    @patch("src.services.import_service.ActivityRepository")
    @patch("src.services.import_service.DATA_DIR")
    @pytest.mark.asyncio
    async def test_no_csv_files_returns_zeros(self, mock_data_dir, mock_repo, tmp_path):
        mock_data_dir.glob = tmp_path.glob

        result = await import_csv_data()

        assert result.files_processed == 0
        assert result.rows_imported == 0
        assert result.rows_skipped == 0
        mock_repo.bulk_insert.assert_not_called()
