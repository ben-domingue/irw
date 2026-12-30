"""Unit and analytical verification tests for analyze_word_norms.py."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

SRC_DIR = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(SRC_DIR))

from analyze_word_norms import (  # noqa: E402
    TABLE_CATALOG,
    analyze_dimension_df,
    compute_anova_icc,
    compute_word_dispersion,
    pearson_r,
    rater_split_half,
    spearman_brown,
    within_word_split_half,
)


def _make_synthetic_df(
    n_words: int,
    n_raters: int,
    sigma_between: float,
    sigma_within: float,
    seed: int = 42,
) -> pd.DataFrame:
    """Balanced complete design: every rater rates every word once."""
    rng = np.random.default_rng(seed)
    mu = rng.normal(0.0, sigma_between, size=n_words)
    rows_w = np.repeat(np.arange(n_words), n_raters)
    rows_r = np.tile(np.arange(n_raters), n_words)
    noise = rng.normal(0.0, sigma_within, size=n_words * n_raters)
    y = mu[rows_w] + noise
    return pd.DataFrame(
        {
            "id": [f"w{i}" for i in rows_w],
            "item": "dim1",
            "rater": [f"r{j}" for j in rows_r],
            "resp": y,
        }
    )


def test_spearman_brown_exact():
    assert spearman_brown(0.0) == pytest.approx(0.0)
    assert spearman_brown(1.0) == pytest.approx(1.0)
    assert spearman_brown(0.5) == pytest.approx(2.0 / 3.0)
    assert spearman_brown(0.8) == pytest.approx(1.6 / 1.8)
    assert math.isnan(spearman_brown(-1.0))


def test_noiseless_ratings_hit_ceiling_one():
    df = _make_synthetic_df(n_words=100, n_raters=20, sigma_between=2.0, sigma_within=0.0, seed=1)
    summary, _ = analyze_dimension_df(df, "syn", "dim1", n_splits=50, ww_splits=20, seed=123)
    assert summary["r_half_mean"] == pytest.approx(1.0, abs=1e-12)
    assert summary["r_sb_mean"] == pytest.approx(1.0, abs=1e-12)
    assert summary["attenuation_ceiling_mean"] == pytest.approx(1.0, abs=1e-12)
    assert summary["ww_r_sb_mean"] == pytest.approx(1.0, abs=1e-12)
    assert summary["icc1"] == pytest.approx(1.0, abs=1e-12)
    assert summary["within_word_var_share"] == pytest.approx(0.0, abs=1e-12)
    assert summary["word_sd_median"] == pytest.approx(0.0, abs=1e-12)
    assert summary["word_iqr_median"] == pytest.approx(0.0, abs=1e-12)


def test_known_variance_components_match_analytical_theory():
    """With sigma_B^2 = 1, sigma_W^2 = 1, k = 20 raters/word:
    - True ICC(1) = 1 / (1 + 1) = 0.50
    - True within-word variance share = 0.50
    - True r_half (10 vs 10 raters) = 1 / (1 + 1/10) = 10/11 = 0.9091
    - True r_sb (20 raters) = 1 / (1 + 1/20) = 20/21 = 0.9524
    - True attenuation ceiling sqrt(r_sb) = sqrt(20/21) = 0.9759
    - True median per-word SD ~= 1.0
    """
    df = _make_synthetic_df(n_words=2000, n_raters=20, sigma_between=1.0, sigma_within=1.0, seed=7)
    summary, _ = analyze_dimension_df(df, "syn", "dim1", n_splits=100, ww_splits=40, seed=99)

    assert summary["r_half_mean"] == pytest.approx(10.0 / 11.0, abs=0.01)
    assert summary["r_sb_mean"] == pytest.approx(20.0 / 21.0, abs=0.008)
    assert summary["attenuation_ceiling_mean"] == pytest.approx(math.sqrt(20.0 / 21.0), abs=0.006)
    assert summary["ww_r_sb_mean"] == pytest.approx(20.0 / 21.0, abs=0.008)
    assert summary["icc1"] == pytest.approx(0.50, abs=0.02)
    assert summary["within_word_var_share"] == pytest.approx(0.50, abs=0.02)
    assert summary["icc1k"] == pytest.approx(20.0 / 21.0, abs=0.008)
    assert summary["word_sd_median"] == pytest.approx(1.0, abs=0.03)


def test_anova_icc_matches_explicit_unbalanced_formula():
    """Cross-check compute_anova_icc on an unbalanced small dataset by hand."""
    # Word 0: [1, 2, 3] (n=3, mean=2); Word 1: [5, 7] (n=2, mean=6); Word 2: [8, 10, 10, 12] (n=4, mean=10)
    w_idx = np.array([0, 0, 0, 1, 1, 2, 2, 2, 2], dtype=np.int64)
    y = np.array([1.0, 2.0, 3.0, 5.0, 7.0, 8.0, 10.0, 10.0, 12.0], dtype=np.float64)
    res = compute_anova_icc(w_idx, y, n_words=3)

    grand = y.mean()  # 58 / 9
    ssb = 3 * (2.0 - grand) ** 2 + 2 * (6.0 - grand) ** 2 + 4 * (10.0 - grand) ** 2
    ssw = (1 + 0 + 1) + (1 + 1) + (4 + 0 + 0 + 4)  # 12.0
    msb = ssb / 2.0
    msw = ssw / 6.0  # 2.0
    k0 = (9.0 - (9.0 + 4.0 + 16.0) / 9.0) / 2.0
    s2b = (msb - msw) / k0
    assert res["k0_effective"] == pytest.approx(k0, abs=1e-12)
    assert res["sigma2_within"] == pytest.approx(msw, abs=1e-12)
    assert res["sigma2_between"] == pytest.approx(s2b, abs=1e-12)
    assert res["icc1"] == pytest.approx(s2b / (s2b + msw), abs=1e-12)
    assert res["icc1k"] == pytest.approx((msb - msw) / msb, abs=1e-12)


def test_pure_noise_gives_zero_reliability():
    df = _make_synthetic_df(n_words=400, n_raters=20, sigma_between=0.0, sigma_within=1.0, seed=11)
    summary, _ = analyze_dimension_df(df, "syn", "dim1", n_splits=80, ww_splits=30, seed=55)
    assert abs(summary["r_half_mean"]) < 0.05
    assert summary["icc1"] < 0.03
    assert summary["within_word_var_share"] > 0.97


def test_duplicate_rater_word_collapsed_prevents_leakage():
    """If the same rater rates a word twice on pure noise, collapsing ensures r_half stays ~0."""
    rng = np.random.default_rng(19)
    n_words, n_raters = 300, 20
    # Pure rater-word noise duplicated identically twice per (word, rater)
    base = _make_synthetic_df(n_words, n_raters, sigma_between=0.0, sigma_within=1.0, seed=19)
    dup = pd.concat([base, base], ignore_index=True)

    summary, _ = analyze_dimension_df(dup, "syn_dup", "dim1", n_splits=60, ww_splits=20, seed=7)
    assert summary["n_rows_total"] == 2 * n_words * n_raters
    assert summary["n_dup_rater_word_collapsed"] == n_words * n_raters
    assert summary["n_obs_unique_rater_word"] == n_words * n_raters
    # Without collapse, random row splitting would leak identical pairs and inflate r_half > 0.5!
    assert abs(summary["r_half_mean"]) < 0.06


def test_dontknow_na_and_single_rater_words_handled():
    df = _make_synthetic_df(n_words=40, n_raters=10, sigma_between=2.0, sigma_within=0.5, seed=3)
    df["dontknow"] = 0
    # Add 5 dontknow rows with NA resp and 1 word with a single valid rater
    extra = pd.DataFrame(
        {
            "id": ["w0", "w1", "w2", "w3", "w4", "solo_word"],
            "item": "dim1",
            "rater": ["r99", "r99", "r99", "r99", "r99", "r0"],
            "resp": [np.nan, np.nan, np.nan, np.nan, np.nan, 3.0],
            "dontknow": [1, 1, 1, 1, 1, 0],
        }
    )
    full = pd.concat([df, extra], ignore_index=True)
    summary, word_df = analyze_dimension_df(full, "syn_na", "dim1", n_splits=40, ww_splits=20, seed=5)
    assert summary["n_rows_total"] == 406
    assert summary["n_rows_valid"] == 401
    assert summary["n_rows_missing_resp"] == 5
    assert summary["n_rows_dontknow"] == 5
    assert summary["n_words_total"] == 41
    assert summary["n_words_ge2_raters"] == 40
    assert summary["raters_per_word_min"] == 1
    assert len(word_df) == 41


def test_determinism_under_fixed_seed():
    df = _make_synthetic_df(n_words=80, n_raters=16, sigma_between=1.5, sigma_within=0.8, seed=23)
    s1, _ = analyze_dimension_df(df, "syn", "dim1", n_splits=50, ww_splits=20, seed=20261217)
    s2, _ = analyze_dimension_df(df, "syn", "dim1", n_splits=50, ww_splits=20, seed=20261217)
    for key in ["r_half_mean", "r_sb_mean", "r_sb_ci_lo", "r_sb_ci_hi", "ww_r_sb_mean", "icc1"]:
        assert s1[key] == s2[key]


def test_table_catalog_has_all_16_word_norms_tables():
    assert len(TABLE_CATALOG) == 16
    assert "brysbaert_2014_concreteness" in TABLE_CATALOG
    assert TABLE_CATALOG["brysbaert_2014_concreteness"]["overlap_tier"] == "exact_source"
