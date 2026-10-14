"""TC-3.8, TC-3.35: Constitution Principle II structural checks."""
import re
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
VALIDATION = BACKEND / "trading" / "validation.py"
LITERALS = [
    "Side must be",
    "Quantity must be greater than 0",
    "Unknown ticker:",
    "Insufficient cash:",
    "Insufficient shares:",
]


def _sources():
    for p in BACKEND.rglob("*.py"):
        rel = p.relative_to(BACKEND)
        if rel.parts[0] in ("tests", ".venv") or ".venv" in rel.parts:
            continue
        yield p


def test_tc_3_8_error_strings_only_in_validation_module():
    for p in _sources():
        if p == VALIDATION:
            continue
        text = p.read_text()
        for lit in LITERALS:
            assert lit not in text, f"{lit!r} duplicated in {p}"
    assert all(lit in VALIDATION.read_text() for lit in LITERALS)


def test_tc_3_8_only_service_calls_validate_trade():
    callers = [p for p in _sources() if p != VALIDATION and re.search(r"\bvalidate_trade\(", p.read_text())]
    assert callers == [BACKEND / "trading" / "service.py"]
    routes = (BACKEND / "portfolio" / "routes.py").read_text()
    assert "validate_trade" not in routes
    assert "execute_trade(" in routes
    assert "TradeRejectedError" in routes


def test_tc_3_35_trade_rejected_error_defined_once():
    defs = [p for p in _sources() if re.search(r"^class TradeRejectedError\b", p.read_text(), re.M)]
    assert defs == [VALIDATION]
    for rel in ("trading/service.py", "portfolio/routes.py"):
        assert "from trading.validation import" in (BACKEND / rel).read_text()
    from trading.validation import TradeRejectedError  # noqa: F401
