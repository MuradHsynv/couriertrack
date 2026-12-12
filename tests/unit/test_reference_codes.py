"""Unit tests for public order references: CT- + 6 chars (Prompt 2C)."""

import re

from couriertrack.orders.service import REFERENCE_ALPHABET, generate_reference

PATTERN = re.compile(r"^CT-[23456789ABCDEFGHJKLMNPQRSTUVWXYZ]{6}$")


def test_alphabet_is_the_32_unambiguous_characters() -> None:
    assert REFERENCE_ALPHABET == "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"
    assert len(set(REFERENCE_ALPHABET)) == 32


def test_alphabet_excludes_look_alike_characters() -> None:
    assert not set("01IO") & set(REFERENCE_ALPHABET)


def test_generated_references_match_the_format() -> None:
    references = [generate_reference() for _ in range(500)]

    assert all(PATTERN.fullmatch(ref) for ref in references)


def test_generated_references_vary() -> None:
    assert len({generate_reference() for _ in range(200)}) > 190
