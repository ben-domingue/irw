"""Psychometric ceiling and rater-dispersion analysis of IRW word_norms tables.

Computes for every (table, item = dimension) in the IRW `word_norms` collection:
  1. Exact rater-level structure (words, raters, valid/missing/dontknow counts,
     duplicate (word, rater) collapses, raters-per-word quantiles).
  2. Empirical human split-half reliability ceiling via repeated random rater
     partitions (mean r_half, Spearman-Brown full-sample r_sb = 2r/(1+r),
     noiseless-predictor attenuation ceiling sqrt(r_sb), and 95% intervals),
     plus balanced within-word split-half and exact one-way ANOVA ICC(1)/ICC(1,k).
  3. Per-word rater dispersion (SD, IQR, within-word variance share 1 - ICC(1),
     and median within-word SD relative to between-word SD).
  4. Exact overlap against Wulff & Cummins's (2026-12-17) PsychNorms 1,000-word
     benchmark and comparison to their 120-prompt persona expectation validities.

Usage:
    .venv/bin/python -I src/analyze_word_norms.py [--n-splits 200] [--seed 20261217]
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
INPUTS_DIR = ROOT / "inputs"
DATA_DIR = ROOT / "data"
OUT_DIR = ROOT / "out"
SILICON_DIR = INPUTS_DIR / "silicon_crowd"

SILICON_MODELS = {
    "deepseek": "DeepSeek-V3",
    "qwen": "Qwen3.5-122B",
    "gemma": "Gemma-3-27B",
    "phi": "Phi-4-mini",
}
SILICON_DIMS = ["valence", "arousal", "concreteness", "humor", "aoa"]

# Curated mapping of all 16 IRW word_norms tables against PsychNorms's 5 dimensions:
# valence (Warriner 2013), arousal (Warriner 2013), concreteness (Brysbaert 2014),
# humor (Engelthaler & Hills 2018), age of acquisition (Kuperman 2012).
TABLE_CATALOG: dict[str, dict[str, str]] = {
    "brysbaert_2014_concreteness": {
        "language": "English",
        "unit": "words",
        "overlap_tier": "exact_source",
        "psychnorms_dims": "concreteness",
        "overlap_note": "Exact trial-level source behind PsychNorms concreteness (Brysbaert, Warriner & Kuperman 2014).",
    },
    "valence_kyrolainen_2021": {
        "language": "English",
        "unit": "words",
        "overlap_tier": "same_lang_same_dim_replication",
        "psychnorms_dims": "valence",
        "overlap_note": "COVID-19 valence replication on 3,600 English words drawn from Warriner et al. (2013).",
    },
    "green_2025_aoa": {
        "language": "English",
        "unit": "words",
        "overlap_tier": "same_lang_same_dim_extension",
        "psychnorms_dims": "aoa",
        "overlap_note": "English print AoA (aoa_read, aoa_write) for 11,074 words extending Kuperman et al. (2012).",
    },
    "green_2026_aoa_mwe": {
        "language": "English",
        "unit": "multiword_expressions",
        "overlap_tier": "same_lang_same_dim_mwe",
        "psychnorms_dims": "aoa",
        "overlap_note": "English AoA for 3,999 multiword expressions (not single lemmas).",
    },
    "concretewords": {
        "language": "English",
        "unit": "multiword_expressions",
        "overlap_tier": "same_lang_same_dim_mwe",
        "psychnorms_dims": "concreteness",
        "overlap_note": "English concreteness for 62,000 multiword expressions (Muraki et al. 2023).",
    },
    "rating_speed_2025": {
        "language": "Dutch",
        "unit": "words",
        "overlap_tier": "cross_lang_same_dim",
        "psychnorms_dims": "valence, arousal (+6 discrete emotions)",
        "overlap_note": "Dutch valence, arousal, and 6 discrete emotions for 24,000 words (Speed & Brysbaert 2024).",
    },
    "huertachavez_2025_anew_mexican": {
        "language": "Spanish (Mexican)",
        "unit": "words",
        "overlap_tier": "cross_lang_same_dim",
        "psychnorms_dims": "valence, arousal (+dominance)",
        "overlap_note": "Mexican Spanish ANEW adaptation (valence, arousal, dominance) for 1,028 words.",
    },
    "martineztomas_2026_pseudowords": {
        "language": "Spanish",
        "unit": "words_and_pseudowords",
        "overlap_tier": "cross_lang_same_dim",
        "psychnorms_dims": "valence, arousal (+wordlikeness)",
        "overlap_note": "Spanish valence, arousal, wordlikeness for 1,200 words and 4,800 pseudowords.",
    },
    "brand_2026_czelex": {
        "language": "Czech",
        "unit": "words",
        "overlap_tier": "cross_lang_same_dim",
        "psychnorms_dims": "concreteness, aoa, valence (+imageability, gender)",
        "overlap_note": "Czech megastudy covering concreteness, AoA, valence, imageability, and gender for 9,576 words.",
    },
    "preininger_2025_sociolex_words": {
        "language": "Czech",
        "unit": "words",
        "overlap_tier": "cross_lang_same_dim",
        "psychnorms_dims": "valence (+gender, location, political)",
        "overlap_note": "Czech valence and 3 socio-semantic dimensions for 3,111 words.",
    },
    "kalimahnorms_alzahrani_2025": {
        "language": "Arabic (MSA)",
        "unit": "words",
        "overlap_tier": "cross_lang_same_dim",
        "psychnorms_dims": "concreteness, aoa",
        "overlap_note": "Modern Standard Arabic AoA and concreteness (2 scales each) for 2,476 words.",
    },
    "lynott_2020_sensorimotor": {
        "language": "English",
        "unit": "words",
        "overlap_tier": "same_lang_other_dim",
        "psychnorms_dims": "none (11 sensorimotor dimensions)",
        "overlap_note": "Lancaster Sensorimotor Norms for 39,954 English words (6 perceptual, 5 action).",
    },
    "spelling2pronounce_edwards2023": {
        "language": "English",
        "unit": "words",
        "overlap_tier": "same_lang_other_dim",
        "psychnorms_dims": "none (spelling-to-pronunciation)",
        "overlap_note": "English spelling-to-pronunciation transparency for 23,282 words.",
    },
    "sensorimotor_repetto_2022": {
        "language": "Italian",
        "unit": "words",
        "overlap_tier": "other_lang_other_dim",
        "psychnorms_dims": "none (11 sensorimotor dimensions)",
        "overlap_note": "Italian Sensorimotor Norms for 959 words (6 perceptual, 5 action).",
    },
    "brysbaert_2024_expected_utility": {
        "language": "Dutch",
        "unit": "words",
        "overlap_tier": "other_lang_other_dim",
        "psychnorms_dims": "none (expected utility)",
        "overlap_note": "Dutch expected utility ratings for 24,037 words.",
    },
    "devarda_2025_iconicita": {
        "language": "Italian",
        "unit": "words",
        "overlap_tier": "other_lang_other_dim",
        "psychnorms_dims": "none (iconicity)",
        "overlap_note": "Italian iconicity ratings for 1,151 ANEW words.",
    },
}


def spearman_brown(r_half: np.ndarray | float) -> np.ndarray | float:
    """Apply Spearman-Brown prophecy formula for doubling sample length: 2r / (1 + r)."""
    arr = np.asarray(r_half, dtype=np.float64)
    denom = 1.0 + arr
    with np.errstate(divide="ignore", invalid="ignore"):
        out = np.where(denom > 0.0, (2.0 * arr) / denom, np.nan)
    if np.ndim(r_half) == 0:
        return float(out)
    return out


def pearson_r(x: np.ndarray, y: np.ndarray) -> float:
    """Fast numerically stable Pearson correlation between two 1D float arrays."""
    if x.size < 2:
        return float("nan")
    dx = x - x.mean()
    dy = y - y.mean()
    denom = math.sqrt(float(np.dot(dx, dx)) * float(np.dot(dy, dy)))
    if denom <= 0.0:
        return float("nan")
    return float(np.dot(dx, dy) / denom)


def compute_anova_icc(w_idx: np.ndarray, y: np.ndarray, n_words: int) -> dict[str, float]:
    """Exact unbalanced one-way random-effects ANOVA and ICC(1) / ICC(1, k0)."""
    cnt = np.bincount(w_idx, minlength=n_words).astype(np.float64)
    sums = np.bincount(w_idx, weights=y, minlength=n_words)
    valid_w = cnt > 0
    cnt = cnt[valid_w]
    sums = sums[valid_w]
    w_count = int(cnt.size)
    n_obs = float(y.size)
    if w_count < 2 or n_obs <= w_count:
        return {
            "icc1": float("nan"),
            "within_word_var_share": float("nan"),
            "icc1k": float("nan"),
            "k0_effective": float("nan"),
            "sigma2_between": float("nan"),
            "sigma2_within": float("nan"),
        }

    means = sums / cnt
    grand_mean = float(y.mean())
    ssb = float(np.sum(cnt * (means - grand_mean) ** 2))
    # Total sum of squares minus SSB equals SSW cleanly with float64 centered y
    sst = float(np.sum((y - grand_mean) ** 2))
    ssw = max(0.0, sst - ssb)

    msb = ssb / (w_count - 1)
    msw = ssw / (n_obs - w_count)
    k0 = (n_obs - float(np.sum(cnt**2)) / n_obs) / (w_count - 1)

    sigma2_b = max(0.0, (msb - msw) / k0) if k0 > 0 else float("nan")
    sigma2_w = msw
    denom_icc1 = sigma2_b + sigma2_w
    icc1 = (sigma2_b / denom_icc1) if denom_icc1 > 0 else float("nan")
    icc1k = ((msb - msw) / msb) if msb > 0 else float("nan")

    return {
        "icc1": float(icc1),
        "within_word_var_share": float(1.0 - icc1) if not math.isnan(icc1) else float("nan"),
        "icc1k": float(icc1k),
        "k0_effective": float(k0),
        "sigma2_between": float(sigma2_b),
        "sigma2_within": float(sigma2_w),
    }


def compute_word_dispersion(w_idx: np.ndarray, y: np.ndarray, n_words: int) -> dict[str, float]:
    """Compute per-word rater SD (ddof=1), IQR, and between-word SD."""
    order = np.argsort(w_idx, kind="mergesort")
    w_sorted = w_idx[order]
    y_sorted = y[order]

    # Group boundaries
    starts = np.flatnonzero(np.concatenate(([True], w_sorted[1:] != w_sorted[:-1])))
    ends = np.concatenate((starts[1:], [w_sorted.size]))
    counts = ends - starts

    means = np.empty(starts.size, dtype=np.float64)
    sds = np.empty(starts.size, dtype=np.float64)
    iqrs = np.empty(starts.size, dtype=np.float64)

    for i in range(starts.size):
        seg = y_sorted[starts[i] : ends[i]]
        means[i] = seg.mean()
        if seg.size >= 2:
            sds[i] = seg.std(ddof=1)
            q25, q75 = np.percentile(seg, [25.0, 75.0])
            iqrs[i] = q75 - q25
        else:
            sds[i] = np.nan
            iqrs[i] = np.nan

    ge2 = counts >= 2
    sds_valid = sds[ge2]
    iqrs_valid = iqrs[ge2]
    means_valid = means[ge2]

    if sds_valid.size == 0:
        return {
            "word_sd_median": float("nan"),
            "word_sd_p25": float("nan"),
            "word_sd_p75": float("nan"),
            "word_sd_p90": float("nan"),
            "word_sd_mean": float("nan"),
            "word_iqr_median": float("nan"),
            "word_iqr_mean": float("nan"),
            "between_word_sd": float("nan"),
            "median_word_sd_to_between_sd": float("nan"),
            "scale_min": float(y.min()) if y.size else float("nan"),
            "scale_max": float(y.max()) if y.size else float("nan"),
            "median_word_sd_pct_scale": float("nan"),
        }

    sd_p25, sd_med, sd_p75, sd_p90 = np.percentile(sds_valid, [25.0, 50.0, 75.0, 90.0])
    between_sd = float(means_valid.std(ddof=1)) if means_valid.size >= 2 else float("nan")
    scale_min = float(y.min())
    scale_max = float(y.max())
    scale_span = scale_max - scale_min

    return {
        "word_sd_median": float(sd_med),
        "word_sd_p25": float(sd_p25),
        "word_sd_p75": float(sd_p75),
        "word_sd_p90": float(sd_p90),
        "word_sd_mean": float(sds_valid.mean()),
        "word_iqr_median": float(np.median(iqrs_valid)),
        "word_iqr_mean": float(iqrs_valid.mean()),
        "between_word_sd": between_sd,
        "median_word_sd_to_between_sd": (
            float(sd_med / between_sd) if between_sd and between_sd > 0 else float("nan")
        ),
        "scale_min": scale_min,
        "scale_max": scale_max,
        "median_word_sd_pct_scale": (
            float(sd_med / scale_span) if scale_span > 0 else float("nan")
        ),
    }


def rater_split_half(
    w_idx: np.ndarray,
    r_idx: np.ndarray,
    y: np.ndarray,
    n_words: int,
    n_raters: int,
    n_splits: int = 200,
    seed: int = 20261217,
) -> dict[str, float]:
    """Empirical split-half reliability via random 50/50 rater partitions."""
    if n_words < 2 or n_raters < 2:
        return {
            "r_half_mean": float("nan"),
            "r_half_sd": float("nan"),
            "r_half_ci_lo": float("nan"),
            "r_half_ci_hi": float("nan"),
            "r_sb_mean": float("nan"),
            "r_sb_ci_lo": float("nan"),
            "r_sb_ci_hi": float("nan"),
            "attenuation_ceiling_mean": float("nan"),
            "attenuation_ceiling_ci_lo": float("nan"),
            "attenuation_ceiling_ci_hi": float("nan"),
            "split_words_mean": float("nan"),
            "n_splits_valid": 0,
        }

    sum_tot = np.bincount(w_idx, weights=y, minlength=n_words)
    cnt_tot = np.bincount(w_idx, minlength=n_words).astype(np.float64)

    rng = np.random.default_rng(seed)
    half_r = n_raters // 2
    r_halfs = np.empty(n_splits, dtype=np.float64)
    n_words_split = np.empty(n_splits, dtype=np.float64)

    for s in range(n_splits):
        perm = rng.permutation(n_raters)
        mask_r = np.zeros(n_raters, dtype=bool)
        mask_r[perm[:half_r]] = True
        in_a = mask_r[r_idx]

        cnt_a = np.bincount(w_idx, weights=in_a, minlength=n_words)
        cnt_b = cnt_tot - cnt_a
        both = (cnt_a >= 1.0) & (cnt_b >= 1.0)
        n_both = int(both.sum())
        n_words_split[s] = n_both
        if n_both < 2:
            r_halfs[s] = np.nan
            continue

        sum_a = np.bincount(w_idx, weights=np.where(in_a, y, 0.0), minlength=n_words)
        sum_b = sum_tot - sum_a
        mean_a = sum_a[both] / cnt_a[both]
        mean_b = sum_b[both] / cnt_b[both]
        r_halfs[s] = pearson_r(mean_a, mean_b)

    valid = np.isfinite(r_halfs)
    r_valid = r_halfs[valid]
    if r_valid.size == 0:
        return {
            "r_half_mean": float("nan"),
            "r_half_sd": float("nan"),
            "r_half_ci_lo": float("nan"),
            "r_half_ci_hi": float("nan"),
            "r_sb_mean": float("nan"),
            "r_sb_ci_lo": float("nan"),
            "r_sb_ci_hi": float("nan"),
            "attenuation_ceiling_mean": float("nan"),
            "attenuation_ceiling_ci_lo": float("nan"),
            "attenuation_ceiling_ci_hi": float("nan"),
            "split_words_mean": float(np.mean(n_words_split)),
            "n_splits_valid": 0,
        }

    r_sb = spearman_brown(r_valid)
    r_sb_finite = r_sb[np.isfinite(r_sb)]
    ceil = np.sqrt(np.clip(r_sb_finite, 0.0, None))

    return {
        "r_half_mean": float(r_valid.mean()),
        "r_half_sd": float(r_valid.std(ddof=1)) if r_valid.size > 1 else 0.0,
        "r_half_ci_lo": float(np.percentile(r_valid, 2.5)),
        "r_half_ci_hi": float(np.percentile(r_valid, 97.5)),
        "r_sb_mean": float(r_sb_finite.mean()) if r_sb_finite.size else float("nan"),
        "r_sb_ci_lo": float(np.percentile(r_sb_finite, 2.5)) if r_sb_finite.size else float("nan"),
        "r_sb_ci_hi": float(np.percentile(r_sb_finite, 97.5)) if r_sb_finite.size else float("nan"),
        "attenuation_ceiling_mean": float(ceil.mean()) if ceil.size else float("nan"),
        "attenuation_ceiling_ci_lo": float(np.percentile(ceil, 2.5)) if ceil.size else float("nan"),
        "attenuation_ceiling_ci_hi": float(np.percentile(ceil, 97.5)) if ceil.size else float("nan"),
        "split_words_mean": float(n_words_split.mean()),
        "n_splits_valid": int(r_valid.size),
    }


def within_word_split_half(
    w_idx: np.ndarray,
    y: np.ndarray,
    n_words: int,
    n_splits: int = 50,
    seed: int = 20261217,
) -> dict[str, float]:
    """Balanced per-word split-half sensitivity check (each word split floor(k/2) vs ceil(k/2))."""
    if n_words < 2:
        return {"ww_r_half_mean": float("nan"), "ww_r_sb_mean": float("nan")}

    order = np.argsort(w_idx, kind="mergesort")
    w_sorted = w_idx[order]
    y_sorted = y[order]

    starts = np.flatnonzero(np.concatenate(([True], w_sorted[1:] != w_sorted[:-1])))
    ends = np.concatenate((starts[1:], [w_sorted.size]))
    counts = ends - starts
    # Only keep words with >= 2 ratings
    keep_w = counts >= 2
    if keep_w.sum() < 2:
        return {"ww_r_half_mean": float("nan"), "ww_r_sb_mean": float("nan")}

    # Precompute within-word rank thresholds for vectorized random shuffling per word
    rng = np.random.default_rng(seed + 1000)
    # Build group id per observation for kept words
    group_len = counts[keep_w]
    n_kept = int(group_len.size)
    # Extract kept slices
    if not np.all(keep_w):
        idx_list = [np.arange(starts[i], ends[i]) for i in np.flatnonzero(keep_w)]
        sel = np.concatenate(idx_list)
        y_kept = y_sorted[sel]
        starts_k = np.concatenate(([0], np.cumsum(group_len)[:-1]))
    else:
        y_kept = y_sorted
        starts_k = starts

    g_ids = np.repeat(np.arange(n_kept, dtype=np.int64), group_len)
    # Half size per word; alternate floor/ceil randomly for odd counts
    half_base = group_len // 2
    is_odd = (group_len % 2) == 1
    sum_tot = np.bincount(g_ids, weights=y_kept, minlength=n_kept)
    cnt_tot = group_len.astype(np.float64)

    r_vals = np.empty(n_splits, dtype=np.float64)
    n_obs_k = y_kept.size
    for s in range(n_splits):
        # Assign random keys and sort within each word via lexsort(rand_key, g_ids)
        # Faster O(N log N) than Python loops when n_kept is 60k words!
        keys = rng.random(n_obs_k)
        # Lexsort: primary = g_ids, secondary = keys
        # Since g_ids is already sorted, adding g_ids * 2.0 + keys sorts strictly within word!
        perm_within = np.argsort(g_ids * 2.0 + keys, kind="quicksort")
        y_shuf = y_kept[perm_within]
        # Cumulative sum trick gives O(N) sum of first half_a elements in each word
        add_one = is_odd & (rng.random(n_kept) < 0.5)
        cnt_a = (half_base + add_one.astype(np.int64)).astype(np.float64)
        csum = np.concatenate(([0.0], np.cumsum(y_shuf)))
        end_a = starts_k + cnt_a.astype(np.int64)
        sum_a = csum[end_a] - csum[starts_k]
        sum_b = sum_tot - sum_a
        cnt_b = cnt_tot - cnt_a
        r_vals[s] = pearson_r(sum_a / cnt_a, sum_b / cnt_b)

    r_valid = r_vals[np.isfinite(r_vals)]
    if r_valid.size == 0:
        return {"ww_r_half_mean": float("nan"), "ww_r_sb_mean": float("nan")}
    return {
        "ww_r_half_mean": float(r_valid.mean()),
        "ww_r_sb_mean": float(np.mean(spearman_brown(r_valid))),
    }


def analyze_dimension_df(
    df_dim: pd.DataFrame,
    table_name: str,
    dim_name: str,
    n_splits: int = 200,
    ww_splits: int = 50,
    seed: int = 20261217,
) -> tuple[dict[str, Any], pd.DataFrame]:
    """Analyze one (table, dimension) slice; return summary dict and per-word means DataFrame."""
    n_rows_total = len(df_dim)
    n_rows_dontknow = (
        int((pd.to_numeric(df_dim["dontknow"], errors="coerce") == 1).sum())
        if "dontknow" in df_dim.columns
        else 0
    )

    resp_num = pd.to_numeric(df_dim["resp"], errors="coerce")
    valid_mask = resp_num.notna() & df_dim["id"].notna() & df_dim["rater"].notna()
    n_rows_valid = int(valid_mask.sum())
    n_rows_missing_resp = n_rows_total - n_rows_valid

    work = pd.DataFrame(
        {
            "id": df_dim.loc[valid_mask, "id"].astype(str).to_numpy(),
            "rater": df_dim.loc[valid_mask, "rater"].astype(str).to_numpy(),
            "resp": resp_num.loc[valid_mask].to_numpy(dtype=np.float64),
        }
    )

    # Collapse repeat (word, rater) observations so one rater never leaks across split halves
    raw_word_means = work.groupby("id", sort=False)["resp"].mean()
    collapsed = work.groupby(["id", "rater"], sort=False, as_index=False)["resp"].mean()
    n_dup_collapsed = len(work) - len(collapsed)

    # Factorize words and raters
    w_codes, w_uniques = pd.factorize(collapsed["id"], sort=False)
    r_codes, r_uniques = pd.factorize(collapsed["rater"], sort=False)
    y = collapsed["resp"].to_numpy(dtype=np.float64)

    n_words_total = int(len(w_uniques))
    n_raters_total = int(len(r_uniques))

    word_counts = np.bincount(w_codes, minlength=n_words_total)
    rater_counts = np.bincount(r_codes, minlength=n_raters_total)

    # Keep words with >= 2 distinct raters for reliability & dispersion
    ge2_word_mask = word_counts >= 2
    n_words_ge2 = int(ge2_word_mask.sum())

    # Build per-word summary table (useful for PsychNorms matching)
    word_sums = np.bincount(w_codes, weights=y, minlength=n_words_total)
    word_means = word_sums / word_counts
    word_df = pd.DataFrame(
        {
            "word": w_uniques.astype(str),
            "n_raters": word_counts,
            "mean_collapsed": word_means,
            "mean_raw": raw_word_means.reindex(w_uniques).to_numpy(dtype=np.float64),
        }
    )

    if n_words_ge2 >= 2:
        obs_keep = ge2_word_mask[w_codes]
        w_sub_raw = w_codes[obs_keep]
        r_sub_raw = r_codes[obs_keep]
        y_sub = y[obs_keep]

        # Re-index compactly
        _, w_sub = np.unique(w_sub_raw, return_inverse=True)
        _, r_sub = np.unique(r_sub_raw, return_inverse=True)
        n_w_sub = int(w_sub.max()) + 1
        n_r_sub = int(r_sub.max()) + 1

        split_res = rater_split_half(
            w_sub, r_sub, y_sub, n_w_sub, n_r_sub, n_splits=n_splits, seed=seed
        )
        ww_res = within_word_split_half(w_sub, y_sub, n_w_sub, n_splits=ww_splits, seed=seed)
        anova_res = compute_anova_icc(w_sub, y_sub, n_w_sub)
        disp_res = compute_word_dispersion(w_sub, y_sub, n_w_sub)
    else:
        split_res = rater_split_half(
            np.array([], dtype=np.int64),
            np.array([], dtype=np.int64),
            np.array([], dtype=np.float64),
            0,
            0,
            n_splits=n_splits,
            seed=seed,
        )
        ww_res = {"ww_r_half_mean": float("nan"), "ww_r_sb_mean": float("nan")}
        anova_res = compute_anova_icc(np.array([], dtype=np.int64), np.array([], dtype=np.float64), 0)
        disp_res = compute_word_dispersion(
            np.array([], dtype=np.int64), np.array([], dtype=np.float64), 0
        )

    rpw_p10, rpw_med, rpw_p90 = (
        np.percentile(word_counts, [10.0, 50.0, 90.0]) if word_counts.size else (np.nan, np.nan, np.nan)
    )

    summary = {
        "table": table_name,
        "item": dim_name,
        "n_rows_total": n_rows_total,
        "n_rows_valid": n_rows_valid,
        "n_rows_missing_resp": n_rows_missing_resp,
        "n_rows_dontknow": n_rows_dontknow,
        "n_dup_rater_word_collapsed": n_dup_collapsed,
        "n_obs_unique_rater_word": int(len(collapsed)),
        "n_words_total": n_words_total,
        "n_words_ge2_raters": n_words_ge2,
        "n_raters_total": n_raters_total,
        "raters_per_word_min": int(word_counts.min()) if word_counts.size else 0,
        "raters_per_word_p10": float(rpw_p10),
        "raters_per_word_median": float(rpw_med),
        "raters_per_word_mean": float(word_counts.mean()) if word_counts.size else float("nan"),
        "raters_per_word_p90": float(rpw_p90),
        "raters_per_word_max": int(word_counts.max()) if word_counts.size else 0,
        "words_per_rater_median": float(np.median(rater_counts)) if rater_counts.size else float("nan"),
        **split_res,
        **ww_res,
        **anova_res,
        **disp_res,
    }
    return summary, word_df


def compute_silicon_crowd_validities() -> tuple[pd.DataFrame, dict[tuple[str, str], pd.Series]]:
    """Compute per-model, per-dimension 120-prompt persona expectation validities from banked data."""
    wn_path = SILICON_DIR / "word_norms.csv"
    resp_dir = SILICON_DIR / "responses"
    if not wn_path.exists() or not resp_dir.exists():
        return pd.DataFrame(), {}

    wn = pd.read_csv(wn_path)
    wn["word_norm"] = wn["item"].astype(str).str.strip().str.lower()
    rows = []
    model_means_map: dict[tuple[str, str], pd.Series] = {}

    for model_key, model_label in SILICON_MODELS.items():
        for dim in SILICON_DIMS:
            p = resp_dir / f"{model_key}__{dim}__persona.parquet"
            if not p.exists():
                continue
            df = pd.read_parquet(p, columns=["item", "slot", "value"])
            # Average expectation readout across the 120 persona prompts per word
            m = df.groupby("item", sort=False)["value"].mean()
            m.index = m.index.astype(str).str.strip().str.lower()
            model_means_map[(model_key, dim)] = m

            aligned = wn[["word_norm", dim]].dropna().copy()
            aligned["pred"] = aligned["word_norm"].map(m)
            aligned = aligned.dropna(subset=["pred"])
            r = pearson_r(aligned["pred"].to_numpy(float), aligned[dim].to_numpy(float))
            rows.append(
                {
                    "model_key": model_key,
                    "model": model_label,
                    "dimension": dim,
                    "n_words": len(aligned),
                    "r_120_persona_expect": r,
                }
            )

    return pd.DataFrame(rows), model_means_map


def run_psychnorms_overlap(
    word_norm_tables: dict[str, pd.DataFrame],
    model_means_map: dict[tuple[str, str], pd.Series],
    n_splits: int,
    ww_splits: int,
    seed: int,
) -> pd.DataFrame:
    """Evaluate human split-half ceilings and model validities on exact PsychNorms word subsets."""
    wn_path = SILICON_DIR / "word_norms.csv"
    if not wn_path.exists():
        return pd.DataFrame()

    wn = pd.read_csv(wn_path)
    wn["word_norm"] = wn["item"].astype(str).str.strip().str.lower()
    pn_set = set(wn["word_norm"])

    # Candidate English word_norms pairs to intersect with the 1,000 PsychNorms words
    checks = [
        ("brysbaert_2014_concreteness", "concreteness", "concreteness", "exact_source"),
        ("valence_kyrolainen_2021", "valence", "valence", "same_lang_replication_of_warriner2013"),
        ("green_2025_aoa", "aoa_read", "aoa", "same_lang_extension_of_kuperman2012"),
        ("green_2025_aoa", "aoa_write", "aoa", "same_lang_extension_of_kuperman2012"),
    ]

    rows = []
    for table_name, irw_item, pn_dim, relation in checks:
        if table_name not in word_norm_tables:
            continue
        df = word_norm_tables[table_name]
        sub = df[df["item"].astype(str) == irw_item].copy()
        sub["word_norm"] = sub["id"].astype(str).str.strip().str.lower()
        sub_pn = sub[sub["word_norm"].isin(pn_set)].copy()
        if sub_pn.empty:
            continue

        # Replace id with normalized word so case differences don't split a word
        sub_pn["id"] = sub_pn["word_norm"]
        summary, word_df = analyze_dimension_df(
            sub_pn,
            table_name=f"{table_name} [PsychNorms subset]",
            dim_name=irw_item,
            n_splits=n_splits,
            ww_splits=ww_splits,
            seed=seed,
        )

        # Correlate IRW human means against PsychNorms published human means
        merged = wn[["word_norm", pn_dim]].merge(
            word_df, left_on="word_norm", right_on="word", how="inner"
        )
        r_irw_vs_pn_collapsed = pearson_r(
            merged["mean_collapsed"].to_numpy(float), merged[pn_dim].to_numpy(float)
        )
        r_irw_vs_pn_raw = pearson_r(
            merged["mean_raw"].to_numpy(float), merged[pn_dim].to_numpy(float)
        )
        max_abs_diff_raw = float(np.max(np.abs(merged["mean_raw"] - merged[pn_dim])))
        max_abs_diff_collapsed = float(np.max(np.abs(merged["mean_collapsed"] - merged[pn_dim])))

        rec: dict[str, Any] = {
            "irw_table": table_name,
            "irw_item": irw_item,
            "psychnorms_dim": pn_dim,
            "relation": relation,
            "n_words_overlap_of_1000": int(len(merged)),
            "r_irw_vs_psychnorms_human_raw": r_irw_vs_pn_raw,
            "r_irw_vs_psychnorms_human_collapsed": r_irw_vs_pn_collapsed,
            "max_abs_diff_raw": max_abs_diff_raw,
            "max_abs_diff_collapsed": max_abs_diff_collapsed,
            "subset_n_raters": summary["n_raters_total"],
            "subset_raters_per_word_min": summary["raters_per_word_min"],
            "subset_raters_per_word_median": summary["raters_per_word_median"],
            "subset_raters_per_word_max": summary["raters_per_word_max"],
            "subset_r_half_mean": summary["r_half_mean"],
            "subset_r_sb_mean": summary["r_sb_mean"],
            "subset_r_sb_ci_lo": summary["r_sb_ci_lo"],
            "subset_r_sb_ci_hi": summary["r_sb_ci_hi"],
            "subset_attenuation_ceiling": summary["attenuation_ceiling_mean"],
            "subset_ww_r_sb_mean": summary["ww_r_sb_mean"],
            "subset_icc1": summary["icc1"],
            "subset_within_word_var_share": summary["within_word_var_share"],
            "subset_word_sd_median": summary["word_sd_median"],
            "subset_word_iqr_median": summary["word_iqr_median"],
            "subset_between_word_sd": summary["between_word_sd"],
        }

        # Add per-model validities on the exact matched subset (vs PsychNorms & vs IRW human mean)
        model_rs_pn = []
        model_rs_irw = []
        for mk in SILICON_MODELS:
            series = model_means_map.get((mk, pn_dim))
            if series is None:
                continue
            m_sub = merged.copy()
            m_sub["pred"] = m_sub["word_norm"].map(series)
            m_sub = m_sub.dropna(subset=["pred"])
            r_vs_pn = pearson_r(m_sub["pred"].to_numpy(float), m_sub[pn_dim].to_numpy(float))
            r_vs_irw = pearson_r(
                m_sub["pred"].to_numpy(float), m_sub["mean_collapsed"].to_numpy(float)
            )
            rec[f"model_{mk}_r_vs_pn"] = r_vs_pn
            rec[f"model_{mk}_r_vs_irw"] = r_vs_irw
            model_rs_pn.append(r_vs_pn)
            model_rs_irw.append(r_vs_irw)

        if model_rs_pn:
            mean_m_pn = float(np.mean(model_rs_pn))
            best_m_pn = float(np.max(model_rs_pn))
            mean_m_irw = float(np.mean(model_rs_irw))
            best_m_irw = float(np.max(model_rs_irw))
            ceil = summary["attenuation_ceiling_mean"]
            rec["model_mean_r_vs_pn"] = mean_m_pn
            rec["model_best_r_vs_pn"] = best_m_pn
            rec["model_mean_r_vs_irw"] = mean_m_irw
            rec["model_best_r_vs_irw"] = best_m_irw
            rec["model_mean_disattenuated_vs_irw"] = (
                mean_m_irw / ceil if ceil and ceil > 0 else float("nan")
            )
            rec["model_best_disattenuated_vs_irw"] = (
                best_m_irw / ceil if ceil and ceil > 0 else float("nan")
            )

        rows.append(rec)

    return pd.DataFrame(rows)


def build_overlap_map() -> pd.DataFrame:
    """Build table-level catalog joining IRW metadata, biblio, and PsychNorms overlap."""
    with open(INPUTS_DIR / "collection_members.csv", newline="", encoding="utf-8") as fh:
        wn_tables = sorted(
            r["table"] for r in csv.DictReader(fh) if r["collection"] == "word_norms"
        )
    with open(INPUTS_DIR / "metadata.csv", newline="", encoding="utf-8") as fh:
        meta = {r["table"]: r for r in csv.DictReader(fh)}
    with open(INPUTS_DIR / "biblio.csv", newline="", encoding="utf-8") as fh:
        bib = {r["table"]: r for r in csv.DictReader(fh)}

    rows = []
    for t in wn_tables:
        m = meta.get(t, {})
        b = bib.get(t, {})
        cat = TABLE_CATALOG.get(t, {})
        rows.append(
            {
                "table": t,
                "dataset": m.get("dataset", ""),
                "language": cat.get("language", ""),
                "unit": cat.get("unit", ""),
                "overlap_tier": cat.get("overlap_tier", ""),
                "psychnorms_dims": cat.get("psychnorms_dims", ""),
                "meta_n_words_id": m.get("n_participants", ""),
                "meta_n_items_dims": m.get("n_items", ""),
                "meta_n_responses": m.get("n_responses", ""),
                "meta_density": m.get("density", ""),
                "doi_paper": b.get("DOI__for_paper_", ""),
                "url_data": b.get("URL__for_data_", ""),
                "derived_license": b.get("Derived_License", ""),
                "reference": b.get("Reference_x", ""),
                "overlap_note": cat.get("overlap_note", ""),
            }
        )
    return pd.DataFrame(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--n-splits", type=int, default=200, help="Number of random rater splits")
    parser.add_argument(
        "--ww-splits", type=int, default=50, help="Number of within-word sensitivity splits"
    )
    parser.add_argument("--seed", type=int, default=20261217, help="RNG seed")
    parser.add_argument("--only", nargs="*", default=None, help="Analyze only named tables")
    args = parser.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    t_start = time.time()

    overlap_map = build_overlap_map()
    overlap_map.to_csv(OUT_DIR / "psychnorms_overlap_map.csv", index=False)
    print(f"Wrote psychnorms_overlap_map.csv ({len(overlap_map)} tables).", flush=True)

    sc_validities, model_means_map = compute_silicon_crowd_validities()
    if not sc_validities.empty:
        sc_validities.to_csv(OUT_DIR / "silicon_crowd_per_dim_validities.csv", index=False)
        overall_mean = sc_validities.groupby("model")["r_120_persona_expect"].mean().mean()
        print(
            f"Wrote silicon_crowd_per_dim_validities.csv "
            f"(4-model x 5-dim mean r = {overall_mean:.6f}; paper Extended Data Table 1 = 0.629258).",
            flush=True,
        )

    only = set(args.only) if args.only else None
    dim_rows = []
    cached_for_pn: dict[str, pd.DataFrame] = {}
    pn_needed = {
        "brysbaert_2014_concreteness",
        "valence_kyrolainen_2021",
        "green_2025_aoa",
    }

    for table_name in overlap_map["table"]:
        if only and table_name not in only:
            continue
        p = DATA_DIR / f"{table_name}.parquet"
        if not p.exists():
            print(f"[MISSING DATA] {table_name}: {p}", flush=True)
            continue

        t0 = time.time()
        df = pd.read_parquet(p)
        if table_name in pn_needed:
            cached_for_pn[table_name] = df

        items = sorted(df["item"].dropna().astype(str).unique())
        for dim_name in items:
            sub = df[df["item"].astype(str) == dim_name]
            summary, _ = analyze_dimension_df(
                sub,
                table_name=table_name,
                dim_name=dim_name,
                n_splits=args.n_splits,
                ww_splits=args.ww_splits,
                seed=args.seed,
            )
            dim_rows.append(summary)
        print(
            f"{table_name:35s} dims={len(items):2d} rows={len(df):10,d} "
            f"done in {time.time() - t0:.2f}s",
            flush=True,
        )

    dim_df = pd.DataFrame(dim_rows)
    dim_df.to_csv(OUT_DIR / "word_norms_ceilings.csv", index=False)
    print(f"Wrote word_norms_ceilings.csv ({len(dim_df)} table-dimensions).", flush=True)

    # Also check English word overlap of lynott & spelling2pronounce with PsychNorms 1,000 words
    extra_overlaps = {}
    wn_path = SILICON_DIR / "word_norms.csv"
    if wn_path.exists():
        pn_words = set(pd.read_csv(wn_path)["item"].astype(str).str.strip().str.lower())
        for tname in [
            "brysbaert_2014_concreteness",
            "valence_kyrolainen_2021",
            "green_2025_aoa",
            "lynott_2020_sensorimotor",
            "spelling2pronounce_edwards2023",
            "concretewords",
            "green_2026_aoa_mwe",
        ]:
            p = DATA_DIR / f"{tname}.parquet"
            if p.exists():
                ids = pd.read_parquet(p, columns=["id"])["id"].dropna().astype(str).str.strip().str.lower().unique()
                extra_overlaps[tname] = {
                    "n_unique_words": int(len(ids)),
                    "n_overlap_psychnorms_1000": int(len(pn_words.intersection(ids))),
                }

    pn_comp = run_psychnorms_overlap(
        cached_for_pn,
        model_means_map,
        n_splits=args.n_splits,
        ww_splits=args.ww_splits,
        seed=args.seed,
    )
    if not pn_comp.empty:
        pn_comp.to_csv(OUT_DIR / "psychnorms_1000_comparison.csv", index=False)
        print(f"Wrote psychnorms_1000_comparison.csv ({len(pn_comp)} comparisons).", flush=True)

    meta_summary = {
        "n_splits": args.n_splits,
        "ww_splits": args.ww_splits,
        "seed": args.seed,
        "n_tables_analyzed": int(dim_df["table"].nunique()) if not dim_df.empty else 0,
        "n_table_dimensions": int(len(dim_df)),
        "english_psychnorms_1000_word_overlaps": extra_overlaps,
        "elapsed_seconds": round(time.time() - t_start, 2),
    }
    (OUT_DIR / "run_summary.json").write_text(json.dumps(meta_summary, indent=2) + "\n")
    print(f"All done in {meta_summary['elapsed_seconds']}s.", flush=True)


if __name__ == "__main__":
    main()
