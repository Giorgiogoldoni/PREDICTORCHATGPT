import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def test_factorchatgpt_snapshot_has_22_etfs():
    rows = read_csv(ROOT / "data" / "factor_universe.csv")
    assert len(rows) == 22
    assert {row["category"] for row in rows} >= {"EQUAL_WEIGHT", "MOMENTUM", "VALUE", "QUALITY", "HIGH_DIVIDEND"}


def test_research_supplement_has_16_etfs():
    rows = read_csv(ROOT / "data" / "research_supplement.csv")
    assert len(rows) == 16


def test_registry_has_unique_isins_and_expected_groups():
    rows = read_csv(ROOT / "data" / "universe_registry.csv")
    isins = [row["isin"] for row in rows]
    assert len(rows) == 38
    assert len(isins) == len(set(isins))
    assert {row["source_group"] for row in rows} == {"FACTORCHATGPT", "RESEARCH_SUPPLEMENT"}
