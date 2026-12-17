"""Paths and config loading shared by the scripts."""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, DATA, FIG, PROMPTS = ROOT / "raw", ROOT / "data", ROOT / "figures", ROOT / "prompts"
# Inside the irw repo (oneoff/llm-respondents) or beside it (irw/oneoff/llm-respondents, next to src/).
_REPO = ROOT.parents[1] if (ROOT.parents[1] / "itemtext").is_dir() else ROOT.parents[1] / "src"
REGISTER = _REPO / "itemtext" / "instrument_rights_register.csv"


def suite() -> pd.DataFrame:
    return pd.read_csv(ROOT / "suite.csv", dtype=str, keep_default_na=False)


def models() -> pd.DataFrame:
    return pd.read_csv(ROOT / "models.csv", dtype={"effort": str})


def prices() -> pd.DataFrame:
    return pd.read_csv(ROOT / "prices.csv")


def row(table: str) -> dict:
    s = suite()
    hit = s[s["table"] == table]
    if hit.empty:
        raise SystemExit(f"{table} is not in suite.csv")
    return hit.iloc[0].to_dict()
