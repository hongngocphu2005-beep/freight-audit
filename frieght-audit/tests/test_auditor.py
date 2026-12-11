import io
from pathlib import Path

import pytest

from auditor import AuditError, audit, explain

D = Path(__file__).parents[1] / "sample_data"
FILES = [D / f"{n}.csv" for n in ("rate_card", "actual_ops", "carrier_bill")]


def test_sample_diffs():
    diffs = [r.diff_amount for r in audit(*FILES)]
    assert diffs == [0, 300000, 1800000, 1600000, 500000, 250000, 0, 0, 0, 2700000, 200000, 3750000]


def test_missing_column():
    with pytest.raises(AuditError):
        audit(io.BytesIO(b"route\nA"), *FILES[1:])


def test_fallback_without_key(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    assert len(explain(audit(*FILES))) == 9
