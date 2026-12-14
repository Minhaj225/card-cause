"""Sampling tests (PLAN §17): deterministic with seed; gold and reading pack disjoint;
dev/test sizes exact."""

from __future__ import annotations

import pytest

from rca.sampling import draw

IDS = list(range(1000, 6000))


def test_deterministic():
    a = draw(IDS, 42, 200, 80, 100)
    b = draw(list(reversed(IDS)), 42, 200, 80, 100)  # input order must not matter
    assert a == b


def test_seed_changes_draw():
    assert draw(IDS, 42, 200, 80, 100) != draw(IDS, 43, 200, 80, 100)


def test_sizes_exact_and_disjoint():
    d = draw(IDS, 42, 200, 80, 100)
    assert len(d.dev) == 80 and len(d.test) == 120 and len(d.reading_pack) == 100
    assert not set(d.dev) & set(d.test)
    assert not set(d.gold) & set(d.reading_pack)
    assert len(set(d.gold)) == 200


def test_pool_too_small():
    with pytest.raises(ValueError):
        draw(list(range(250)), 42, 200, 80, 100)
