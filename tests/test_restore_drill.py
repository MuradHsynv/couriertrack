import pytest

from restore_drill import check_summary


def test_consistent_restore():
    data = b"007|12|3|28|0\n"
    assert "orders=12" in check_summary(data, data)


@pytest.mark.parametrize("invalid", [b"", b"007|12|3|28|2", b"007|12|3|28|0\n008|1|1|1|0"])
def test_missing_schema_or_invalid_history(invalid):
    with pytest.raises(ValueError):
        check_summary(invalid, invalid)


def test_restore_must_match_source():
    with pytest.raises(ValueError, match="Totals differ"):
        check_summary(b"007|12|3|28|0", b"007|11|3|28|0")
