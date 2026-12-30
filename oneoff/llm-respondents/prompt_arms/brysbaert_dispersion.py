"""Zero-cost rater-dispersion bridge between Wulff & Cummins (2026) and IRW brysbaert_2014_concreteness.

Pairs all 1,000 PsychNorms concreteness words across 4 models (deepseek, gemma, phi, qwen)
and 2 prompt arms (persona, placebo; 120 prompts each) against trial-level human ratings
and demographic covariates (cov_age, cov_gender, cov_education) in IRW
brysbaert_2014_concreteness.

Tests:
  (a) Does prompt-to-prompt SD across the 120 persona / placebo prompts correlate with
      human per-word rater SD (Pearson r, Spearman rho)?
  (b) How large is prompt-to-prompt SD relative to human per-word rater SD?
  (c) Do human demographic covariates (cov_age, cov_gender, cov_education) explain
      within-word human rater variance, and does persona beat placebo on tracking
      per-word human disagreement?

Usage:
    python -m prompt_arms.brysbaert_dispersion
"""
from __future__ import annotations

import json
import math
import os
from pathlib import Path
from typing import Any

import httpx
import numpy as np
import pandas as pd
from scipy import stats

from .design import OUT_DIR, RAW_DIR, SEED

SILICON_MODELS = {
    "deepseek": "DeepSeek-V3",
    "gemma": "Gemma-3-27B",
    "phi": "Phi-4-mini",
    "qwen": "Qwen3.5-122B",
}
SILICON_ARMS = ("persona", "placebo")
SILICON_RAW_BASE = "https://raw.githubusercontent.com/dwulff/silicon-crowd/main/data/responses"

_WN_ENV = os.environ.get("WORD_NORMS_ROOT")
WORD_NORMS_ROOT = Path(_WN_ENV) if _WN_ENV else None
LOCAL_SILICON_DIR = (WORD_NORMS_ROOT / "inputs" / "silicon_crowd" / "responses") if WORD_NORMS_ROOT else None
LOCAL_BRYSBAERT_MIN_PARQUET = (WORD_NORMS_ROOT / "data" / "brysbaert_2014_concreteness.parquet") if WORD_NORMS_ROOT else None

SILICON_CACHE_DIR = RAW_DIR / "silicon_crowd"
BRYSBAERT_COVS_CACHE = RAW_DIR / "brysbaert_2014_concreteness_covs.parquet"

OUT_JSON = OUT_DIR / "brysbaert_dispersion.json"
OUT_CSV = OUT_DIR / "brysbaert_dispersion.csv"


def fetch_silicon_parquet(model: str, arm: str) -> Path:
    """Return local path to silicon-crowd concreteness parquet, downloading if needed."""
    if LOCAL_SILICON_DIR is not None:
        local_existing = LOCAL_SILICON_DIR / f"{model}__concreteness__{arm}.parquet"
        if local_existing.exists() and local_existing.stat().st_size > 1000:
            return local_existing

    cached = SILICON_CACHE_DIR / f"{model}__concreteness__{arm}.parquet"
    if cached.exists() and cached.stat().st_size > 1000:
        return cached

    SILICON_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    url = f"{SILICON_RAW_BASE}/{model}/concreteness__{arm}.parquet"
    with httpx.Client(timeout=httpx.Timeout(120.0), follow_redirects=True) as client:
        resp = client.get(url)
        resp.raise_for_status()
        cached.write_bytes(resp.content)
    return cached


def load_brysbaert_human(include_covariates: bool = True) -> tuple[pd.DataFrame, str]:
    """Load brysbaert_2014_concreteness with demographic covariates (cached in raw/)."""
    if include_covariates and BRYSBAERT_COVS_CACHE.exists():
        return pd.read_parquet(BRYSBAERT_COVS_CACHE), "redivis_cached_with_covs"

    if include_covariates:
        try:
            import redivis

            tbl = (
                redivis.organization("datapages")
                .dataset("item_response_warehouse_11")
                .table("brysbaert_2014_concreteness")
            )
            cols = ["id", "resp", "rater", "dontknow", "cov_age", "cov_gender", "cov_education"]
            df = tbl.to_pandas_dataframe(variables=cols)
            BRYSBAERT_COVS_CACHE.parent.mkdir(parents=True, exist_ok=True)
            df.to_parquet(BRYSBAERT_COVS_CACHE, index=False)
            return df, "redivis_live_with_covs"
        except Exception as exc:
            print(f"[warn] Redivis covariate fetch failed ({type(exc).__name__}: {exc}); falling back to local cache.")

    if LOCAL_BRYSBAERT_MIN_PARQUET is not None and LOCAL_BRYSBAERT_MIN_PARQUET.exists():
        return pd.read_parquet(LOCAL_BRYSBAERT_MIN_PARQUET), "local_minimal_no_covs"
    raise FileNotFoundError("Could not load brysbaert_2014_concreteness from Redivis or local cache")


def _parse_token_variances(dist_series: pd.Series) -> np.ndarray:
    """Compute within-prompt discrete variance sum_k p_k (k - mu)^2 for k in 1..5."""
    scores = np.array([1.0, 2.0, 3.0, 4.0, 5.0], dtype=np.float64)
    out = np.full(len(dist_series), np.nan, dtype=np.float64)
    for idx, raw in enumerate(dist_series):
        if not isinstance(raw, str) or not raw:
            continue
        parts = raw.split(",")
        if len(parts) != 5:
            continue
        p = np.array([float(x) for x in parts], dtype=np.float64)
        s = p.sum()
        if s <= 0:
            continue
        p /= s
        mu = float(np.dot(p, scores))
        out[idx] = float(np.dot(p, (scores - mu) ** 2))
    return out


def summarize_silicon_arm(parquet_path: Path) -> pd.DataFrame:
    """Summarize 120-prompt silicon-crowd concreteness responses per word."""
    df = pd.read_parquet(parquet_path)
    df["word"] = df["item"].astype(str).str.strip().str.lower()
    df["token_var"] = _parse_token_variances(df["dist"])

    g = df.groupby("word", sort=True)
    summary = pd.DataFrame(
        {
            "n_slots": g["value"].count(),
            "llm_mean": g["value"].mean(),
            "sd_prompt": g["value"].std(ddof=1),
            "var_between": g["value"].var(ddof=0),
            "mean_token_var": g["token_var"].mean(),
        }
    ).reset_index()
    summary["sd_token"] = np.sqrt(np.clip(summary["mean_token_var"], 0.0, None))
    summary["sd_total"] = np.sqrt(
        np.clip(summary["var_between"] + summary["mean_token_var"], 0.0, None)
    )
    return summary


def steiger_dependent_r_test(r_xy: float, r_xz: float, r_yz: float, n: int) -> tuple[float, float]:
    """Steiger (1980) z-test comparing two dependent correlations r(X,Y) vs r(X,Z)."""
    if n <= 3:
        return float("nan"), float("nan")
    z_xy = np.arctanh(np.clip(r_xy, -0.999999, 0.999999))
    z_xz = np.arctanh(np.clip(r_xz, -0.999999, 0.999999))
    r_bar = 0.5 * (r_xy + r_xz)
    denom_f = 1.0 - r_bar**2
    if denom_f <= 1e-12:
        return float("nan"), float("nan")
    f = min((1.0 - r_yz) / (2.0 * denom_f), 1.0 / denom_f)
    h = (1.0 - f * r_bar**2) / denom_f
    se = math.sqrt(max(1e-15, (2.0 * (1.0 - r_yz) * h) / (n - 3)))
    z = (z_xy - z_xz) / se
    p = float(2.0 * stats.norm.sf(abs(z)))
    return float(z), p


def paired_corr_bootstrap(
    x: np.ndarray,
    y1: np.ndarray,
    y2: np.ndarray,
    n_boot: int = 2000,
    seed: int = SEED,
) -> dict[str, float]:
    """Paired bootstrap 95% CI on Pearson (r1 - r2) and Spearman (rho1 - rho2)."""
    rng = np.random.default_rng(seed)
    n = len(x)
    dr = np.empty(n_boot, dtype=np.float64)
    drho = np.empty(n_boot, dtype=np.float64)
    for b in range(n_boot):
        idx = rng.integers(0, n, size=n)
        xb, y1b, y2b = x[idx], y1[idx], y2[idx]
        dr[b] = np.corrcoef(xb, y1b)[0, 1] - np.corrcoef(xb, y2b)[0, 1]
        drho[b] = stats.spearmanr(xb, y1b).statistic - stats.spearmanr(xb, y2b).statistic
    return {
        "delta_r_ci_lo": round(float(np.percentile(dr, 2.5)), 6),
        "delta_r_ci_hi": round(float(np.percentile(dr, 97.5)), 6),
        "delta_rho_ci_lo": round(float(np.percentile(drho, 2.5)), 6),
        "delta_rho_ci_hi": round(float(np.percentile(drho, 97.5)), 6),
    }


def _ols_r2_fast(y: np.ndarray, X: np.ndarray) -> tuple[float, float, int]:
    """Fast OLS R^2 and adjusted R^2 via QR/lstsq on centered y and X."""
    n = len(y)
    yc = y - y.mean()
    tss = float(np.dot(yc, yc))
    if tss <= 1e-15 or X.shape[1] == 0:
        return 0.0, 0.0, 0
    Xc = X - X.mean(axis=0, keepdims=True)
    beta, _, rank, _ = np.linalg.lstsq(Xc, yc, rcond=None)
    yhat = Xc @ beta
    rss = float(np.dot(yc - yhat, yc - yhat))
    r2 = max(0.0, min(1.0, 1.0 - rss / tss))
    adj_r2 = 1.0 - (1.0 - r2) * (n - 1) / (n - rank - 1) if n > rank + 1 else float("nan")
    return float(r2), float(adj_r2), int(rank)


def analyze_human_demographics(human_df: pd.DataFrame, words_1000: set[str]) -> dict[str, Any]:
    """Decompose within-word human rater variance using cov_age, cov_gender, cov_education and rater FE."""
    cov_cols = ["cov_age", "cov_gender", "cov_education"]
    present = [c for c in cov_cols if c in human_df.columns]
    if not present:
        return {"available": False, "present_columns": []}

    def _run_subset(sub: pd.DataFrame, label: str, compute_per_word: bool) -> dict[str, Any]:
        work = sub[["word", "resp", "rater", *present]].copy()
        work["resp"] = pd.to_numeric(work["resp"], errors="coerce")
        work = work.dropna(subset=["resp"])
        n_total_ratings = len(work)

        # Within-word residual: e_wr = Y_wr - Ybar_w
        word_means = work.groupby("word")["resp"].transform("mean")
        work["resid"] = work["resp"] - word_means
        total_var = float(work["resp"].var(ddof=1))
        within_var = float(work["resid"].var(ddof=1))
        eta2_word = float(1.0 - within_var / total_var) if total_var > 0 else float("nan")

        # Rater fixed-effect share of within-word variance (SS_rater / SS_within)
        rater_means = work.groupby("rater")["resid"].transform("mean")
        ss_within = float(np.sum(work["resid"].to_numpy(dtype=np.float64) ** 2))
        ss_rater = float(np.sum(rater_means.to_numpy(dtype=np.float64) ** 2))
        n_raters_unique = int(work["rater"].nunique())
        r2_rater_fe = float(ss_rater / ss_within) if ss_within > 0 else float("nan")
        # Adjusted rater FE R^2 correcting for degrees of freedom
        n_obs = len(work)
        adj_r2_rater_fe = (
            float(1.0 - (1.0 - r2_rater_fe) * (n_obs - 1) / (n_obs - n_raters_unique))
            if n_obs > n_raters_unique
            else float("nan")
        )

        # Clean demographic covariates (cast away pyarrow extension dtypes safely)
        if "cov_age" in work.columns:
            age_arr = pd.to_numeric(work["cov_age"].astype("object"), errors="coerce").to_numpy(dtype=np.float64, copy=True)
            age_arr[(age_arr < 10) | (age_arr > 100)] = np.nan
            work["cov_age_num"] = age_arr
        if "cov_gender" in work.columns:
            g_raw = work["cov_gender"].astype("object")
            g_clean = pd.Series(
                [
                    None
                    if (v is None or pd.isna(v) or str(v).strip().upper() in ("", "NAN", "NONE", "NA", "NULL", "<NA>"))
                    else str(v).strip().upper()
                    for v in g_raw
                ],
                index=work.index,
                dtype="object",
            )
            work["cov_gender_clean"] = g_clean
        if "cov_education" in work.columns:
            e_raw = work["cov_education"].astype("object")
            e_clean = pd.Series(
                [
                    None
                    if (v is None or pd.isna(v) or str(v).strip().lower() in ("", "nan", "none", "na", "null", "<na>"))
                    else str(v).strip().lower()
                    for v in e_raw
                ],
                index=work.index,
                dtype="object",
            )
            work["cov_edu_clean"] = e_clean

        complete_cols = []
        if "cov_age_num" in work.columns:
            complete_cols.append("cov_age_num")
        if "cov_gender_clean" in work.columns:
            complete_cols.append("cov_gender_clean")
        if "cov_edu_clean" in work.columns:
            complete_cols.append("cov_edu_clean")

        comp = work.dropna(subset=complete_cols).copy()
        n_complete = len(comp)
        comp_frac = float(n_complete / n_total_ratings) if n_total_ratings else 0.0

        # Pooled within-word demographic R^2 (age linear+quad, gender dummies, education dummies)
        X_parts = []
        single_r2: dict[str, float] = {}
        y_res = comp["resid"].to_numpy(dtype=np.float64)

        if "cov_age_num" in comp.columns and n_complete > 10:
            age_v = comp["cov_age_num"].to_numpy(dtype=np.float64)
            age_c = age_v - age_v.mean()
            X_age = np.column_stack([age_c, age_c**2])
            r2_a, _, _ = _ols_r2_fast(y_res, X_age)
            single_r2["cov_age"] = round(r2_a, 6)
            X_parts.append(X_age)

        if "cov_gender_clean" in comp.columns and n_complete > 10:
            X_gen = pd.get_dummies(comp["cov_gender_clean"], drop_first=True, dtype=np.float64).to_numpy()
            r2_g, _, _ = _ols_r2_fast(y_res, X_gen)
            single_r2["cov_gender"] = round(r2_g, 6)
            X_parts.append(X_gen)

        if "cov_edu_clean" in comp.columns and n_complete > 10:
            X_edu = pd.get_dummies(comp["cov_edu_clean"], drop_first=True, dtype=np.float64).to_numpy()
            r2_e, _, _ = _ols_r2_fast(y_res, X_edu)
            single_r2["cov_education"] = round(r2_e, 6)
            X_parts.append(X_edu)

        X_all = np.hstack(X_parts) if X_parts else np.empty((n_complete, 0))
        r2_demo, adj_r2_demo, df_demo = _ols_r2_fast(y_res, X_all)

        # Also test demographic R^2 on rater-level mean leniency (1 row per rater)
        rater_df = comp.groupby("rater", as_index=False).agg(
            mean_resid=("resid", "mean"),
            cov_age_num=("cov_age_num", "first"),
            cov_gender_clean=("cov_gender_clean", "first"),
            cov_edu_clean=("cov_edu_clean", "first"),
        )
        Xr_parts = []
        if len(rater_df) > 10:
            a_r = rater_df["cov_age_num"].to_numpy(dtype=np.float64)
            a_rc = a_r - a_r.mean()
            Xr_parts.append(np.column_stack([a_rc, a_rc**2]))
            Xr_parts.append(pd.get_dummies(rater_df["cov_gender_clean"], drop_first=True, dtype=np.float64).to_numpy())
            Xr_parts.append(pd.get_dummies(rater_df["cov_edu_clean"], drop_first=True, dtype=np.float64).to_numpy())
            r2_rater_demo, adj_r2_rater_demo, _ = _ols_r2_fast(
                rater_df["mean_resid"].to_numpy(dtype=np.float64), np.hstack(Xr_parts)
            )
        else:
            r2_rater_demo = adj_r2_rater_demo = float("nan")

        per_word_info: dict[str, Any] = {}
        edu_ord_map = {
            "some high school": 1.0,
            "high school graduate": 2.0,
            "some college - no degree": 3.0,
            "associates degree": 4.0,
            "bachelors degree": 5.0,
            "masters degree": 6.0,
            "doctorate": 7.0,
        }
        if compute_per_word and n_complete > 0:
            pw_r2, pw_adj_r2, pw_p = [], [], []
            for _, wgrp in comp.groupby("word"):
                if len(wgrp) < 15:
                    continue
                yw = wgrp["resp"].to_numpy(dtype=np.float64)
                if np.std(yw) <= 1e-12:
                    pw_r2.append(0.0)
                    pw_adj_r2.append(0.0)
                    pw_p.append(1.0)
                    continue
                # Linear age + female indicator + ordinal education (compact 3 df for ~25 raters/word)
                age_w = wgrp["cov_age_num"].to_numpy(dtype=np.float64)
                fem_w = wgrp["cov_gender_clean"].isin(["F", "FEMALE"]).to_numpy(dtype=np.float64)
                edu_w = wgrp["cov_edu_clean"].map(edu_ord_map).fillna(
                    pd.to_numeric(wgrp["cov_edu_clean"], errors="coerce")
                ).fillna(0.0).to_numpy(dtype=np.float64)
                Xw = np.column_stack([age_w, fem_w, edu_w])
                r2w, ar2w, kw = _ols_r2_fast(yw, Xw)
                pw_r2.append(r2w)
                pw_adj_r2.append(ar2w)
                n_w = len(yw)
                if kw > 0 and n_w > kw + 1 and r2w < 1.0:
                    f_stat = (r2w / kw) / ((1.0 - r2w) / (n_w - kw - 1))
                    pw_p.append(float(stats.f.sf(f_stat, kw, n_w - kw - 1)))
                else:
                    pw_p.append(1.0)
            if pw_r2:
                per_word_info = {
                    "n_words_tested": len(pw_r2),
                    "median_r2_3df": round(float(np.median(pw_r2)), 6),
                    "mean_r2_3df": round(float(np.mean(pw_r2)), 6),
                    "median_adj_r2_3df": round(float(np.median(pw_adj_r2)), 6),
                    "mean_adj_r2_3df": round(float(np.mean(pw_adj_r2)), 6),
                    "frac_words_p_lt_05": round(float(np.mean(np.array(pw_p) < 0.05)), 6),
                }

        return {
            "subset": label,
            "n_ratings": n_total_ratings,
            "n_complete_cov_ratings": n_complete,
            "complete_cov_fraction": round(comp_frac, 6),
            "n_unique_raters": n_raters_unique,
            "eta2_word": round(eta2_word, 6),
            "within_word_variance_share_raw": round(1.0 - eta2_word, 6),
            "pooled_within_word_demo_r2": round(r2_demo, 6),
            "pooled_within_word_demo_adj_r2": round(adj_r2_demo, 6),
            "pooled_within_word_demo_df": df_demo,
            "pooled_single_covariate_r2": single_r2,
            "rater_fe_within_word_r2": round(r2_rater_fe, 6),
            "rater_fe_within_word_adj_r2": round(adj_r2_rater_fe, 6),
            "rater_leniency_demo_r2": round(r2_rater_demo, 6),
            "rater_leniency_demo_adj_r2": round(adj_r2_rater_demo, 6),
            "cov_distributions": {
                "age_mean": round(float(comp["cov_age_num"].mean()), 2) if n_complete else None,
                "age_sd": round(float(comp["cov_age_num"].std(ddof=1)), 2) if n_complete > 1 else None,
                "gender_counts": comp["cov_gender_clean"].value_counts().head(5).to_dict(),
                "education_counts": comp["cov_edu_clean"].value_counts().head(8).to_dict(),
            },
            "per_word_demo_regression": per_word_info,
        }

    sub_1000 = human_df[human_df["word"].isin(words_1000)]
    return {
        "available": True,
        "present_columns": present,
        "psychnorms_1000": _run_subset(sub_1000, "psychnorms_1000", compute_per_word=True),
        "full_brysbaert": _run_subset(human_df, "full_brysbaert", compute_per_word=False),
    }


def run_bridge() -> dict[str, Any]:
    """Execute the full zero-cost brysbaert_2014_concreteness rater-dispersion bridge."""
    human_raw, human_source = load_brysbaert_human(include_covariates=True)
    human_raw["word"] = human_raw["id"].astype(str).str.strip().str.lower()
    human_raw["resp"] = pd.to_numeric(human_raw["resp"], errors="coerce")
    valid_mask = human_raw["resp"].notna()
    if "dontknow" in human_raw.columns:
        dk = pd.to_numeric(human_raw["dontknow"], errors="coerce").fillna(0)
        valid_mask &= dk != 1
    human_valid = human_raw.loc[valid_mask].copy()

    # Load all 8 silicon-crowd concreteness parquets (4 models x 2 arms)
    silicon_summaries: dict[tuple[str, str], pd.DataFrame] = {}
    words_set: set[str] | None = None
    for m in SILICON_MODELS:
        for arm in SILICON_ARMS:
            p = fetch_silicon_parquet(m, arm)
            s = summarize_silicon_arm(p)
            silicon_summaries[(m, arm)] = s
            wset = set(s["word"])
            words_set = wset if words_set is None else (words_set & wset)

    assert words_set is not None
    human_1000 = human_valid[human_valid["word"].isin(words_set)].copy()

    # Collapse duplicate (word, rater) if any by mean, matching word-norms-ceiling-1715
    if human_1000.duplicated(["word", "rater"]).any():
        human_1000_dedup = (
            human_1000.groupby(["word", "rater"], as_index=False)["resp"].mean()
        )
    else:
        human_1000_dedup = human_1000[["word", "rater", "resp"]]

    hg = human_1000_dedup.groupby("word", sort=True)["resp"]
    human_word_stats = pd.DataFrame(
        {
            "word": hg.mean().index,
            "human_mean": hg.mean().to_numpy(dtype=np.float64),
            "human_sd": hg.std(ddof=1).to_numpy(dtype=np.float64),
            "human_n_raters": hg.count().to_numpy(dtype=np.int64),
        }
    )

    n_overlap = len(human_word_stats)
    human_sd_median = float(human_word_stats["human_sd"].median())
    human_sd_mean = float(human_word_stats["human_sd"].mean())
    human_between_word_sd = float(human_word_stats["human_mean"].std(ddof=1))

    rows: list[dict[str, Any]] = []
    comparisons: list[dict[str, Any]] = []

    for m, display_name in SILICON_MODELS.items():
        merged_arms: dict[str, pd.DataFrame] = {}
        for arm in SILICON_ARMS:
            merged = human_word_stats.merge(silicon_summaries[(m, arm)], on="word", how="inner")
            merged_arms[arm] = merged

            h_mean = merged["human_mean"].to_numpy(dtype=np.float64)
            h_sd = merged["human_sd"].to_numpy(dtype=np.float64)
            l_mean = merged["llm_mean"].to_numpy(dtype=np.float64)
            sd_p = merged["sd_prompt"].to_numpy(dtype=np.float64)
            sd_t = merged["sd_token"].to_numpy(dtype=np.float64)
            sd_tot = merged["sd_total"].to_numpy(dtype=np.float64)

            r_mean, p_mean = stats.pearsonr(l_mean, h_mean)
            r_sd_p, p_sd_p = stats.pearsonr(sd_p, h_sd)
            rho_sd_p, prho_sd_p = stats.spearmanr(sd_p, h_sd)
            r_sd_tot, p_sd_tot = stats.pearsonr(sd_tot, h_sd)
            rho_sd_tot, _ = stats.spearmanr(sd_tot, h_sd)
            r_sd_tok, _ = stats.pearsonr(sd_t, h_sd)
            rho_sd_tok, _ = stats.spearmanr(sd_t, h_sd)

            # Partial correlation controlling for quadratic human_mean (boundary/floor-ceiling effect!)
            X_mean = np.column_stack([h_mean, h_mean**2])
            Xc = X_mean - X_mean.mean(axis=0, keepdims=True)
            b_h, _, _, _ = np.linalg.lstsq(Xc, h_sd - h_sd.mean(), rcond=None)
            b_l, _, _, _ = np.linalg.lstsq(Xc, sd_p - sd_p.mean(), rcond=None)
            res_h = (h_sd - h_sd.mean()) - Xc @ b_h
            res_l = (sd_p - sd_p.mean()) - Xc @ b_l
            partial_r_sd_p = float(np.corrcoef(res_h, res_l)[0, 1])

            rows.append(
                {
                    "model": m,
                    "model_name": display_name,
                    "arm": arm,
                    "n_words": len(merged),
                    "mean_validity_r": round(float(r_mean), 6),
                    "sd_prompt_median": round(float(np.median(sd_p)), 6),
                    "sd_prompt_mean": round(float(np.mean(sd_p)), 6),
                    "human_sd_median": round(human_sd_median, 6),
                    "human_sd_mean": round(human_sd_mean, 6),
                    "sd_prompt_ratio_median": round(float(np.median(sd_p) / human_sd_median), 6),
                    "sd_prompt_ratio_mean": round(float(np.mean(sd_p) / human_sd_mean), 6),
                    "sd_prompt_word_ratio_median": round(float(np.median(sd_p[h_sd > 0] / h_sd[h_sd > 0])), 6),
                    "sd_prompt_vs_human_sd_r": round(float(r_sd_p), 6),
                    "sd_prompt_vs_human_sd_p": float(p_sd_p),
                    "sd_prompt_vs_human_sd_rho": round(float(rho_sd_p), 6),
                    "sd_prompt_vs_human_sd_rho_p": float(prho_sd_p),
                    "sd_prompt_vs_human_sd_partial_r_ctrl_mean2": round(partial_r_sd_p, 6),
                    "sd_token_median": round(float(np.median(sd_t)), 6),
                    "sd_token_ratio_median": round(float(np.median(sd_t) / human_sd_median), 6),
                    "sd_token_vs_human_sd_r": round(float(r_sd_tok), 6),
                    "sd_token_vs_human_sd_rho": round(float(rho_sd_tok), 6),
                    "sd_total_median": round(float(np.median(sd_tot)), 6),
                    "sd_total_ratio_median": round(float(np.median(sd_tot) / human_sd_median), 6),
                    "sd_total_vs_human_sd_r": round(float(r_sd_tot), 6),
                    "sd_total_vs_human_sd_rho": round(float(rho_sd_tot), 6),
                }
            )

        # Direct paired persona vs placebo comparison on the same 1,000 words
        mp = merged_arms["persona"].sort_values("word")
        ml = merged_arms["placebo"].sort_values("word")
        assert (mp["word"].to_numpy() == ml["word"].to_numpy()).all()
        h_sd = mp["human_sd"].to_numpy(dtype=np.float64)
        p_sd = mp["sd_prompt"].to_numpy(dtype=np.float64)
        l_sd = ml["sd_prompt"].to_numpy(dtype=np.float64)

        r_pers = float(np.corrcoef(h_sd, p_sd)[0, 1])
        r_plac = float(np.corrcoef(h_sd, l_sd)[0, 1])
        r_pl = float(np.corrcoef(p_sd, l_sd)[0, 1])
        rho_pers = float(stats.spearmanr(h_sd, p_sd).statistic)
        rho_plac = float(stats.spearmanr(h_sd, l_sd).statistic)
        z_st, p_st = steiger_dependent_r_test(r_pers, r_plac, r_pl, len(h_sd))
        boot = paired_corr_bootstrap(h_sd, p_sd, l_sd, n_boot=2000, seed=SEED)

        comparisons.append(
            {
                "model": m,
                "model_name": display_name,
                "n_words": len(h_sd),
                "r_persona": round(r_pers, 6),
                "r_placebo": round(r_plac, 6),
                "delta_r_persona_minus_placebo": round(r_pers - r_plac, 6),
                "r_persona_vs_placebo_sd": round(r_pl, 6),
                "steiger_z": round(z_st, 4),
                "steiger_p": float(p_st),
                "rho_persona": round(rho_pers, 6),
                "rho_placebo": round(rho_plac, 6),
                "delta_rho_persona_minus_placebo": round(rho_pers - rho_plac, 6),
                "median_sd_prompt_persona_over_placebo": round(
                    float(np.median(p_sd) / np.median(l_sd)), 4
                ),
                "mean_sd_prompt_persona_over_placebo": round(
                    float(np.mean(p_sd) / np.mean(l_sd)), 4
                ),
                **boot,
            }
        )

    demo_analysis = analyze_human_demographics(human_valid, words_set)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(OUT_CSV, index=False)

    out = {
        "meta": {
            "human_source": human_source,
            "n_overlap_words": n_overlap,
            "n_human_ratings_1000": int(len(human_1000_dedup)),
            "human_raters_per_word_median": float(human_word_stats["human_n_raters"].median()),
            "human_sd_median": round(human_sd_median, 6),
            "human_sd_mean": round(human_sd_mean, 6),
            "human_between_word_sd": round(human_between_word_sd, 6),
            "seed": SEED,
        },
        "models": rows,
        "persona_vs_placebo": comparisons,
        "human_demographics": demo_analysis,
    }
    OUT_JSON.write_text(json.dumps(out, indent=2), encoding="utf-8")
    return out


def main() -> None:
    res = run_bridge()
    m = res["meta"]
    print(
        f"Brysbaert concreteness bridge ({m['human_source']}): "
        f"N={m['n_overlap_words']} words, median human rater SD={m['human_sd_median']:.4f}, "
        f"mean human rater SD={m['human_sd_mean']:.4f}"
    )
    print("\nPer model x arm (prompt-to-prompt SD vs human per-word rater SD):")
    for r in res["models"]:
        print(
            f"  {r['model']:8s} {r['arm']:7s} | mean_r={r['mean_validity_r']:.4f} | "
            f"sd_prompt={r['sd_prompt_median']:.4f} (ratio={r['sd_prompt_ratio_median']:.3f}x human) | "
            f"r(sd_p, h_sd)={r['sd_prompt_vs_human_sd_r']:.4f} (rho={r['sd_prompt_vs_human_sd_rho']:.4f}, "
            f"partial_r={r['sd_prompt_vs_human_sd_partial_r_ctrl_mean2']:.4f}) | "
            f"sd_tot_ratio={r['sd_total_ratio_median']:.3f}x r(sd_tot)={r['sd_total_vs_human_sd_r']:.4f}"
        )
    print("\nPaired persona vs placebo comparison on tracking human per-word SD:")
    for c in res["persona_vs_placebo"]:
        print(
            f"  {c['model']:8s} | delta_r={c['delta_r_persona_minus_placebo']:+.4f} "
            f"(95% CI [{c['delta_r_ci_lo']:+.4f}, {c['delta_r_ci_hi']:+.4f}], Steiger z={c['steiger_z']:+.2f}, p={c['steiger_p']:.3g}) | "
            f"delta_rho={c['delta_rho_persona_minus_placebo']:+.4f} | "
            f"sd_pers/sd_plac={c['median_sd_prompt_persona_over_placebo']:.2f}x"
        )
    hd = res["human_demographics"]
    if hd.get("available"):
        p1 = hd["psychnorms_1000"]
        pf = hd["full_brysbaert"]
        print("\nHuman demographic covariates (cov_age, cov_gender, cov_education):")
        print(
            f"  PsychNorms 1,000 ({p1['n_complete_cov_ratings']:,}/{p1['n_ratings']:,} ratings, {p1['complete_cov_fraction']:.1%} complete): "
            f"within-word demo R2={p1['pooled_within_word_demo_r2']:.5f} (adj={p1['pooled_within_word_demo_adj_r2']:.5f}), "
            f"single={p1['pooled_single_covariate_r2']}, "
            f"rater FE R2={p1['rater_fe_within_word_r2']:.4f} (adj={p1['rater_fe_within_word_adj_r2']:.4f}), "
            f"per-word median adj R2={p1['per_word_demo_regression'].get('median_adj_r2_3df')}"
        )
        print(
            f"  Full Brysbaert ({pf['n_complete_cov_ratings']:,}/{pf['n_ratings']:,} ratings): "
            f"within-word demo R2={pf['pooled_within_word_demo_r2']:.5f} (adj={pf['pooled_within_word_demo_adj_r2']:.5f}), "
            f"rater FE R2={pf['rater_fe_within_word_r2']:.4f} (adj={pf['rater_fe_within_word_adj_r2']:.4f})"
        )
    print(f"\nWrote {OUT_JSON} and {OUT_CSV}")


if __name__ == "__main__":
    main()
