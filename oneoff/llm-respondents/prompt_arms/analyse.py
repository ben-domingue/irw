"""Psychometric analysis for the prompt-arms GCBS extension.

Pulls psychotools_conspiracist humans anonymously from Redivis (cached in raw/),
implements exact GRM EAP scoring using mirt 1.46.1 parameters from
../data/psychotools_conspiracist__page_data.json, and computes:
  1. Distribution placement & spread (mean_theta, sd_theta, sd_ratio, pct_of_mean,
     1-Wasserstein W1, KS D, unique patterns, modal share, NA rate, item-mean r).
  2. Attribute-explained variance (OLS R^2, adjusted R^2, permutation p-value,
     and single-attribute marginal R^2) for persona vs placebo prompts.
  3. Item-level conditional bias Delta_j = Ybar_j - E[mu_j(theta_hat)] and paired
     context reversal (whole_form - item_alone), spotlighting item q5.
  4. Covariance structure (Mantel r vs human 15x15 correlation matrix, mean
     off-diagonal r, leading eigenvalue ratio lambda1/lambda2) and Yen's Q3
     local dependence (mean Q3, mean |Q3|, max |Q3|, share |Q3| > 0.20).

Usage:
    python -m prompt_arms.analyse [--include-ben-baseline]
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats

from .design import (
    DATA_DIR,
    DEMOGRAPHIC_FIELDS,
    OUT_DIR,
    PARENT_ROOT,
    PLACEBO_FIELDS,
    PROFILES_DESIGN_CSV,
    RAW_DIR,
    SEED,
    load_models,
    write_profiles_design,
)

BEN_PAGE_DATA_JSON = PARENT_ROOT / "data" / "psychotools_conspiracist__page_data.json"
BEN_LLM_CSV = PARENT_ROOT / "data" / "psychotools_conspiracist__llm.csv"
HUMAN_CACHE_CSV = RAW_DIR / "psychotools_conspiracist__human.csv"
PROMPT_ARMS_LLM_CSV = DATA_DIR / "psychotools_conspiracist__prompt_arms_llm.csv"
RESULTS_JSON = DATA_DIR / "prompt_arms_results.json"


class GRMScorer:
    """Exact unidimensional Graded Response Model EAP scorer matching mirt defaults."""

    def __init__(
        self,
        items: list[str],
        a: np.ndarray,
        b: np.ndarray,
        quadpts: int = 61,
        theta_lim: tuple[float, float] = (-6.0, 6.0),
    ) -> None:
        self.items = list(items)
        self.a = np.asarray(a, dtype=np.float64)
        self.b = np.asarray(b, dtype=np.float64)
        self.n_items = len(self.items)
        self.n_cats = self.b.shape[1] + 1
        self.grid = np.linspace(theta_lim[0], theta_lim[1], quadpts, dtype=np.float64)
        prior = stats.norm.pdf(self.grid, loc=0.0, scale=1.0)
        self.prior = prior / prior.sum()
        self.log_prior = np.log(np.clip(self.prior, 1e-300, 1.0))

        # Precompute category probabilities on the quadrature grid: (J, K, Q)
        logits = self.a[:, None, None] * (self.grid[None, None, :] - self.b[:, :, None])
        p_star = 1.0 / (1.0 + np.exp(-logits))
        probs = np.empty((self.n_items, self.n_cats, quadpts), dtype=np.float64)
        probs[:, 0, :] = 1.0 - p_star[:, 0, :]
        for k in range(1, self.n_cats - 1):
            probs[:, k, :] = p_star[:, k - 1, :] - p_star[:, k, :]
        probs[:, self.n_cats - 1, :] = p_star[:, self.n_cats - 2, :]
        self.grid_probs = np.clip(probs, 1e-300, 1.0)
        self.grid_log_probs = np.log(self.grid_probs)

    @classmethod
    def from_page_data(cls, page_data: dict[str, Any]) -> "GRMScorer":
        pars = page_data["pars"]
        items = [p["item"] for p in pars]
        a = np.array([float(p["a"]) for p in pars], dtype=np.float64)
        b_cols = sorted(
            [k for k in pars[0].keys() if k.startswith("b") and k[1:].isdigit()],
            key=lambda s: int(s[1:]),
        )
        b = np.array([[float(p[c]) for c in b_cols] for p in pars], dtype=np.float64)
        return cls(items=items, a=a, b=b)

    def score_matrix(self, M: np.ndarray) -> np.ndarray:
        """Return EAP theta vector for response matrix M of shape (N, J) with NaN for missing."""
        arr = np.asarray(M, dtype=np.float64)
        n = arr.shape[0]
        thetas = np.full(n, np.nan, dtype=np.float64)
        for i in range(n):
            row = arr[i]
            obs = ~np.isnan(row)
            if not np.any(obs):
                continue
            j_idx = np.flatnonzero(obs)
            k_idx = row[obs].astype(np.int64)
            ll = self.grid_log_probs[j_idx, k_idx, :].sum(axis=0)
            ll -= ll.max()
            post = self.prior * np.exp(ll)
            post_sum = post.sum()
            if post_sum > 0:
                thetas[i] = float(np.dot(self.grid, post) / post_sum)
        return thetas

    def expected_scores(self, theta: np.ndarray) -> np.ndarray:
        """Compute E[Y_j | theta_i] for theta shape (N,) -> shape (N, J)."""
        th = np.asarray(theta, dtype=np.float64)
        # (N, J, K-1)
        logits = self.a[None, :, None] * (th[:, None, None] - self.b[None, :, :])
        p_star = 1.0 / (1.0 + np.exp(-logits))
        # For ordered categories 0, 1, ..., K-1: E[Y] = sum_{k=1}^{K-1} P(Y >= k)
        return np.sum(p_star, axis=2)


def fetch_or_load_human(
    cache_path: Path = HUMAN_CACHE_CSV,
    page_data: dict[str, Any] | None = None,
) -> pd.DataFrame:
    """Load psychotools_conspiracist humans from local cache or anonymously from Redivis."""
    if cache_path.exists():
        df = pd.read_csv(cache_path, dtype={"id": str, "item": str})
    else:
        import redivis

        table = (
            redivis.organization("datapages")
            .dataset("item_response_warehouse")
            .table("psychotools_conspiracist")
        )
        df = table.to_pandas_dataframe()
        df = df[["id", "item", "resp"]].copy()
        df["id"] = df["id"].astype(str)
        df["item"] = df["item"].astype(str)
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        df.sort_values(["id", "item"]).to_csv(cache_path, index=False)

    n_humans = df["id"].nunique()
    if n_humans != 2449:
        raise ValueError(f"Expected 2449 human respondents in psychotools_conspiracist, got {n_humans}")

    if page_data is not None:
        human_means_ref = {
            r["item"]: float(r["mean"])
            for r in page_data["means"]
            if r["group"] == "human"
        }
        obs_means = df.groupby("item")["resp"].mean().to_dict()
        max_diff = max(
            abs(float(obs_means[it]) - human_means_ref[it]) for it in human_means_ref
        )
        if max_diff > 1e-3:
            raise ValueError(
                f"Human item means differ from page_data.json (max_diff={max_diff:.6f})"
            )
    return df


def to_wide(df: pd.DataFrame, items: list[str]) -> tuple[list[str], np.ndarray]:
    """Pivot long (id, item, resp) to wide (N, J) float64 array with NaN for missing."""
    ids = list(dict.fromkeys(df["id"].astype(str)))
    id_idx = {pid: i for i, pid in enumerate(ids)}
    item_idx = {it: j for j, it in enumerate(items)}
    M = np.full((len(ids), len(items)), np.nan, dtype=np.float64)
    for pid, it, val in zip(df["id"].astype(str), df["item"].astype(str), df["resp"]):
        if it in item_idx and pd.notna(val):
            M[id_idx[pid], item_idx[it]] = float(val)
    return ids, M


def response_patterns(M: np.ndarray) -> list[str]:
    """Format each row as a compact 15-char pattern string ('x' for NA)."""
    pats: list[str] = []
    for row in M:
        pats.append("".join("x" if np.isnan(v) else str(int(round(v))) for v in row))
    return pats


def _safe_float(v: Any) -> float | None:
    if v is None:
        return None
    f = float(v)
    return None if (math.isnan(f) or math.isinf(f)) else f


def compute_ols_r2_and_perm(
    y: np.ndarray,
    X_df: pd.DataFrame,
    n_perm: int = 2000,
    seed: int = SEED,
) -> dict[str, Any]:
    """Compute OLS R^2, adjusted R^2, rank, and exact fast QR-projection permutation p-value."""
    y = np.asarray(y, dtype=np.float64)
    valid = ~np.isnan(y)
    y = y[valid]
    n = len(y)
    if n < 3:
        return {"n": n, "df_model": 0, "r2": None, "adj_r2": None, "perm_p": None}

    yc = y - y.mean()
    tss = float(np.dot(yc, yc))
    if tss <= 1e-15:
        return {"n": n, "df_model": 0, "r2": 0.0, "adj_r2": 0.0, "perm_p": 1.0}

    dummies = pd.get_dummies(X_df.iloc[np.flatnonzero(valid)], drop_first=True, dtype=np.float64)
    if dummies.shape[1] == 0:
        return {"n": n, "df_model": 0, "r2": 0.0, "adj_r2": 0.0, "perm_p": 1.0}

    Xc = dummies.to_numpy(dtype=np.float64)
    Xc = Xc - Xc.mean(axis=0, keepdims=True)

    # Orthonormal basis for column space of centered X via SVD (handles rank deficiency cleanly)
    U, s, _ = np.linalg.svd(Xc, full_matrices=False)
    tol = max(Xc.shape) * np.finfo(np.float64).eps * (s[0] if len(s) else 1.0)
    rank = int(np.sum(s > tol))
    if rank == 0:
        return {"n": n, "df_model": 0, "r2": 0.0, "adj_r2": 0.0, "perm_p": 1.0}

    Q = U[:, :rank]  # (n, rank) with Q^T Q = I
    proj_y = Q.T @ yc
    r2 = float(np.dot(proj_y, proj_y) / tss)
    r2 = max(0.0, min(1.0, r2))
    adj_r2 = (
        float(1.0 - (1.0 - r2) * (n - 1) / (n - rank - 1))
        if n > rank + 1
        else None
    )

    rng = np.random.default_rng(seed)
    # Vectorized permutations: generate (n, n_perm) permuted yc
    perms = np.empty((n, n_perm), dtype=np.float64)
    for b in range(n_perm):
        perms[:, b] = rng.permutation(yc)
    proj_perm = Q.T @ perms  # (rank, n_perm)
    r2_perm = np.sum(proj_perm * proj_perm, axis=0) / tss
    perm_p = float((1 + int(np.sum(r2_perm >= r2 - 1e-12))) / (1 + n_perm))

    return {
        "n": n,
        "df_model": rank,
        "r2": round(r2, 6),
        "adj_r2": round(adj_r2, 6) if adj_r2 is not None else None,
        "perm_p": round(perm_p, 6),
    }


def compute_attribute_r2(
    thetas: np.ndarray,
    replicates: list[int],
    prompt_arm: str,
    profiles_df: pd.DataFrame,
    n_perm: int = 2000,
    seed: int = SEED,
) -> dict[str, Any]:
    """Compute full and single-attribute R^2 of theta on demographic (persona) or placebo attributes."""
    fields = list(DEMOGRAPHIC_FIELDS) if prompt_arm == "persona" else list(PLACEBO_FIELDS)
    sub_prof = profiles_df[profiles_df["prompt_arm"] == prompt_arm].set_index("replicate")
    matched = sub_prof.loc[replicates, fields].reset_index(drop=True)

    full = compute_ols_r2_and_perm(thetas, matched, n_perm=n_perm, seed=seed)
    per_attr: dict[str, float | None] = {}
    for col in fields:
        res_c = compute_ols_r2_and_perm(thetas, matched[[col]], n_perm=100, seed=seed)
        per_attr[col] = res_c["r2"]

    return {
        **full,
        "marginal_r2": per_attr,
    }


def _pairwise_corr_matrix(M: np.ndarray) -> np.ndarray:
    """Pairwise Pearson correlation matrix (J x J) with NaN for undefined/constant pairs."""
    df = pd.DataFrame(M)
    return df.corr(method="pearson").to_numpy(dtype=np.float64)


def compute_covariance_and_q3(
    M: np.ndarray,
    thetas: np.ndarray,
    scorer: GRMScorer,
    human_corr: np.ndarray,
) -> dict[str, Any]:
    """Compute Mantel r vs human correlation matrix, mean off-diag r, lambda1/lambda2, and Yen's Q3."""
    J = M.shape[1]
    iu = np.triu_indices(J, k=1)

    R = _pairwise_corr_matrix(M)
    r_upper = R[iu]
    h_upper = human_corr[iu]

    col_sds = np.nanstd(M, axis=0, ddof=1)
    n_constant_items = int(np.sum(~np.isfinite(col_sds) | (col_sds <= 1e-12)))

    finite_mask = np.isfinite(r_upper) & np.isfinite(h_upper)
    n_valid_pairs = int(np.sum(finite_mask))

    if n_valid_pairs >= 3 and np.std(r_upper[finite_mask]) > 1e-12:
        mantel_r = float(np.corrcoef(r_upper[finite_mask], h_upper[finite_mask])[0, 1])
    else:
        mantel_r = None

    mean_offdiag_r = float(np.mean(r_upper[finite_mask])) if n_valid_pairs > 0 else None

    # Eigenvalue ratio on correlation submatrix of non-constant items
    active = np.flatnonzero(np.isfinite(col_sds) & (col_sds > 1e-12))
    lambda1_lambda2: float | None = None
    lambda1_share: float | None = None
    if len(active) >= 2:
        R_sub = R[np.ix_(active, active)]
        R_sub = np.where(np.isfinite(R_sub), R_sub, 0.0)
        np.fill_diagonal(R_sub, 1.0)
        eigvals = np.sort(np.linalg.eigvalsh(R_sub))[::-1]
        if eigvals[1] > 1e-9:
            lambda1_lambda2 = float(eigvals[0] / eigvals[1])
        pos_sum = float(np.sum(np.maximum(eigvals, 0.0)))
        if pos_sum > 0:
            lambda1_share = float(eigvals[0] / pos_sum)

    # Yen's Q3: correlation of GRM residuals e_ij = Y_ij - E[Y_j | theta_hat_i]
    valid_th = np.isfinite(thetas)
    if np.sum(valid_th) >= 3:
        mu = scorer.expected_scores(thetas[valid_th])
        resid = M[valid_th] - mu
        Q3_mat = _pairwise_corr_matrix(resid)
        q3_upper = Q3_mat[iu]
        q3_fin = q3_upper[np.isfinite(q3_upper)]
        q3_n_pairs = int(len(q3_fin))
        if q3_n_pairs > 0:
            q3_mean = float(np.mean(q3_fin))
            q3_mean_abs = float(np.mean(np.abs(q3_fin)))
            q3_max_abs = float(np.max(np.abs(q3_fin)))
            q3_frac_gt_02 = float(np.mean(np.abs(q3_fin) > 0.20))
        else:
            q3_mean = q3_mean_abs = q3_max_abs = q3_frac_gt_02 = None
    else:
        q3_n_pairs = 0
        q3_mean = q3_mean_abs = q3_max_abs = q3_frac_gt_02 = None

    return {
        "n_constant_items": n_constant_items,
        "n_valid_pairs": n_valid_pairs,
        "mantel_r": _safe_float(mantel_r),
        "mean_offdiag_r": _safe_float(mean_offdiag_r),
        "lambda1_lambda2": _safe_float(lambda1_lambda2),
        "lambda1_share": _safe_float(lambda1_share),
        "q3_n_pairs": q3_n_pairs,
        "q3_mean": _safe_float(q3_mean),
        "q3_mean_abs": _safe_float(q3_mean_abs),
        "q3_max_abs": _safe_float(q3_max_abs),
        "q3_frac_gt_02": _safe_float(q3_frac_gt_02),
    }


def load_combined_llm_df(
    prompt_arms_csv: Path = PROMPT_ARMS_LLM_CSV,
    include_ben_baseline: bool = True,
) -> pd.DataFrame:
    """Load prompt_arms LLM long CSV and optionally append Ben's neutral baseline where absent."""
    frames: list[pd.DataFrame] = []
    existing_keys: set[tuple[str, str, str]] = set()

    if prompt_arms_csv.exists() and prompt_arms_csv.stat().st_size > 10:
        pa = pd.read_csv(prompt_arms_csv, dtype={"id": str, "item": str})
        if not pa.empty:
            if "cov_model_label" not in pa.columns:
                id_to_label = {m.model_id: m.label for m in load_models()}
                pa["cov_model_label"] = pa["cov_model"].map(id_to_label).fillna(pa["cov_model"])
            pa["source"] = "prompt_arms"
            frames.append(pa)
            for row in pa[["cov_model_label", "cov_prompt_arm", "cov_mode"]].drop_duplicates().itertuples(index=False):
                existing_keys.add((str(row[0]), str(row[1]), str(row[2])))

    if include_ben_baseline and BEN_LLM_CSV.exists():
        ben = pd.read_csv(BEN_LLM_CSV, dtype={"id": str, "item": str})
        id_to_label = {m.model_id: m.label for m in load_models()}
        ben["cov_model_label"] = ben["cov_model"].map(id_to_label).fillna(ben["cov_model"])
        ben["cov_provider"] = "anthropic"
        ben["cov_prompt_arm"] = "neutral"
        ben["cov_mode"] = ben["cov_arm"]
        ben["cov_arm"] = "neutral__" + ben["cov_mode"]
        ben["cov_profile_id"] = ben["cov_replicate"].map(lambda r: f"neutral_r{int(r):02d}")
        ben["source"] = "ben_baseline"
        keep_mask = [
            (str(lbl), "neutral", str(md)) not in existing_keys
            for lbl, md in zip(ben["cov_model_label"], ben["cov_mode"])
        ]
        ben = ben.loc[keep_mask]
        if not ben.empty:
            frames.append(ben)

    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)


def run_analysis(
    include_ben_baseline: bool = True,
    n_perm: int = 2000,
) -> dict[str, Any]:
    """Run all psychometric diagnostics and write JSON + CSV outputs."""
    page_data = json.loads(BEN_PAGE_DATA_JSON.read_text(encoding="utf-8"))
    scorer = GRMScorer.from_page_data(page_data)
    items = scorer.items

    human_df = fetch_or_load_human(page_data=page_data)
    _, H = to_wide(human_df, items)
    th_h = scorer.score_matrix(H)
    human_sd_theta = float(np.nanstd(th_h, ddof=1))
    human_mean_theta = float(np.nanmean(th_h))
    human_item_means = np.nanmean(H, axis=0)
    human_corr = _pairwise_corr_matrix(H)
    human_cov_q3 = compute_covariance_and_q3(H, th_h, scorer, human_corr)
    human_pats = response_patterns(H)
    h_pat_counts = pd.Series(human_pats).value_counts()

    # Human density on fixed grid [-3.5, 3.5]
    kde = stats.gaussian_kde(th_h[np.isfinite(th_h)])
    grid_x = np.linspace(-3.5, 3.5, 141)
    grid_y = kde(grid_x)

    if not PROFILES_DESIGN_CSV.exists():
        profiles_df = write_profiles_design()
    else:
        profiles_df = pd.read_csv(PROFILES_DESIGN_CSV, keep_default_na=False)

    llm_df = load_combined_llm_df(include_ben_baseline=include_ben_baseline)

    summary_rows: list[dict[str, Any]] = []
    attr_r2_rows: list[dict[str, Any]] = []
    cov_q3_rows: list[dict[str, Any]] = []
    item_bias_rows: list[dict[str, Any]] = []
    context_rev_rows: list[dict[str, Any]] = []
    run_points: list[dict[str, Any]] = []

    # Human reference rows
    cov_q3_rows.append(
        {
            "model_label": "human",
            "provider": "human",
            "prompt_arm": "human",
            "mode": "human",
            "source": "irw_human",
            **human_cov_q3,
        }
    )

    if not llm_df.empty:
        # Cache wide matrices & expected scores per (model_label, prompt_arm, mode) for paired analysis
        group_cache: dict[tuple[str, str, str], dict[str, Any]] = {}

        group_cols = ["cov_model_label", "cov_model", "cov_provider", "cov_prompt_arm", "cov_mode", "source"]
        for key, grp in llm_df.groupby(group_cols, sort=True):
            model_label, model_id, provider, prompt_arm, mode, source = key
            # Order by replicate
            rep_map = (
                grp[["id", "cov_replicate"]]
                .drop_duplicates()
                .sort_values("cov_replicate")
            )
            ordered_ids = rep_map["id"].astype(str).tolist()
            replicates = [int(r) for r in rep_map["cov_replicate"].tolist()]

            ids_w, M_raw = to_wide(grp, items)
            pos = {pid: i for i, pid in enumerate(ids_w)}
            M = np.vstack([M_raw[pos[pid]] for pid in ordered_ids])
            th = scorer.score_matrix(M)
            fin_th = th[np.isfinite(th)]
            pats = response_patterns(M)
            pat_counts = pd.Series(pats).value_counts()

            mean_th = float(np.mean(fin_th)) if len(fin_th) else np.nan
            sd_th = float(np.std(fin_th, ddof=1)) if len(fin_th) > 1 else np.nan
            sd_ratio = float(sd_th / human_sd_theta) if np.isfinite(sd_th) else np.nan
            pct_mean = float(np.mean(th_h <= mean_th)) if np.isfinite(mean_th) else np.nan
            w1 = float(stats.wasserstein_distance(fin_th, th_h)) if len(fin_th) else np.nan
            ks_d = float(stats.ks_2samp(fin_th, th_h).statistic) if len(fin_th) else np.nan

            item_means = np.nanmean(M, axis=0)
            valid_im = np.isfinite(item_means) & np.isfinite(human_item_means)
            if np.sum(valid_im) >= 3 and np.std(item_means[valid_im]) > 1e-12:
                item_mean_r = float(np.corrcoef(item_means[valid_im], human_item_means[valid_im])[0, 1])
            else:
                item_mean_r = np.nan

            na_rate = float(np.mean(np.isnan(M)))

            summary_rows.append(
                {
                    "model_label": model_label,
                    "model_id": model_id,
                    "provider": provider,
                    "prompt_arm": prompt_arm,
                    "mode": mode,
                    "arm": f"{prompt_arm}__{mode}",
                    "source": source,
                    "n": len(ordered_ids),
                    "n_scored": int(len(fin_th)),
                    "mean_theta": _safe_float(mean_th),
                    "sd_theta": _safe_float(sd_th),
                    "sd_ratio": _safe_float(sd_ratio),
                    "pct_of_mean": _safe_float(pct_mean),
                    "w1_theta": _safe_float(w1),
                    "ks_d": _safe_float(ks_d),
                    "unique_patterns": int(len(pat_counts)),
                    "modal_share": _safe_float(float(pat_counts.iloc[0]) / len(ordered_ids)),
                    "na_rate": _safe_float(na_rate),
                    "item_mean_r": _safe_float(item_mean_r),
                }
            )

            for pid, rep, t_val in zip(ordered_ids, replicates, th):
                run_points.append(
                    {
                        "model_label": model_label,
                        "provider": provider,
                        "prompt_arm": prompt_arm,
                        "mode": mode,
                        "replicate": rep,
                        "theta": _safe_float(t_val),
                    }
                )

            # Attribute R^2 for persona and placebo
            if prompt_arm in ("persona", "placebo"):
                r2_res = compute_attribute_r2(
                    thetas=th,
                    replicates=replicates,
                    prompt_arm=prompt_arm,
                    profiles_df=profiles_df,
                    n_perm=n_perm,
                    seed=SEED,
                )
                attr_r2_rows.append(
                    {
                        "model_label": model_label,
                        "provider": provider,
                        "prompt_arm": prompt_arm,
                        "mode": mode,
                        "source": source,
                        "n": r2_res["n"],
                        "df_model": r2_res["df_model"],
                        "r2": r2_res["r2"],
                        "adj_r2": r2_res["adj_r2"],
                        "perm_p": r2_res["perm_p"],
                        **{f"r2_{k}": v for k, v in r2_res["marginal_r2"].items()},
                    }
                )

            # Covariance & Yen's Q3
            cq = compute_covariance_and_q3(M, th, scorer, human_corr)
            cov_q3_rows.append(
                {
                    "model_label": model_label,
                    "provider": provider,
                    "prompt_arm": prompt_arm,
                    "mode": mode,
                    "source": source,
                    **cq,
                }
            )

            # Item-level conditional bias Delta_j = Ybar_j - mean(mu_j(theta_hat_i))
            mu_mat = np.full_like(M, np.nan)
            fin_idx = np.isfinite(th)
            if np.any(fin_idx):
                mu_mat[fin_idx] = scorer.expected_scores(th[fin_idx])

            delta_j_arr = np.full(len(items), np.nan)
            for j, it in enumerate(items):
                obs_j = np.isfinite(M[:, j]) & np.isfinite(mu_mat[:, j])
                y_bar = float(np.nanmean(M[:, j])) if np.any(np.isfinite(M[:, j])) else np.nan
                mu_bar = float(np.mean(mu_mat[obs_j, j])) if np.any(obs_j) else np.nan
                delta_j = y_bar - mu_bar if (np.isfinite(y_bar) and np.isfinite(mu_bar)) else np.nan
                delta_j_arr[j] = delta_j
                item_bias_rows.append(
                    {
                        "model_label": model_label,
                        "provider": provider,
                        "prompt_arm": prompt_arm,
                        "mode": mode,
                        "source": source,
                        "item": it,
                        "obs_mean": _safe_float(y_bar),
                        "expected_mean": _safe_float(mu_bar),
                        "delta_bias": _safe_float(delta_j),
                        "human_mean": _safe_float(human_item_means[j]),
                        "raw_shift_vs_human": _safe_float(y_bar - human_item_means[j]),
                        "na_rate": _safe_float(float(np.mean(np.isnan(M[:, j])))),
                    }
                )

            group_cache[(model_label, prompt_arm, mode)] = {
                "provider": provider,
                "source": source,
                "replicates": replicates,
                "M": M,
                "delta_j": delta_j_arr,
            }

        # Paired context reversal: whole_form - item_alone per (model_label, prompt_arm, item)
        pairs_seen = sorted({(k[0], k[1]) for k in group_cache.keys()})
        for model_label, prompt_arm in pairs_seen:
            wf = group_cache.get((model_label, prompt_arm, "whole_form"))
            ia = group_cache.get((model_label, prompt_arm, "item_alone"))
            if wf is None or ia is None:
                continue
            wf_pos = {r: i for i, r in enumerate(wf["replicates"])}
            ia_pos = {r: i for i, r in enumerate(ia["replicates"])}
            shared_reps = sorted(set(wf_pos) & set(ia_pos))
            if not shared_reps:
                continue
            wf_idx = [wf_pos[r] for r in shared_reps]
            ia_idx = [ia_pos[r] for r in shared_reps]
            M_wf = wf["M"][wf_idx]
            M_ia = ia["M"][ia_idx]

            for j, it in enumerate(items):
                diffs = M_wf[:, j] - M_ia[:, j]
                fin = diffs[np.isfinite(diffs)]
                n_p = int(len(fin))
                mean_wf = float(np.nanmean(M_wf[:, j])) if np.any(np.isfinite(M_wf[:, j])) else np.nan
                mean_ia = float(np.nanmean(M_ia[:, j])) if np.any(np.isfinite(M_ia[:, j])) else np.nan
                mean_diff = float(np.mean(fin)) if n_p > 0 else np.nan
                sd_diff = float(np.std(fin, ddof=1)) if n_p > 1 else np.nan
                if n_p > 1 and sd_diff > 1e-12:
                    t_stat = float(mean_diff / (sd_diff / math.sqrt(n_p)))
                    p_val = float(2.0 * stats.t.sf(abs(t_stat), df=n_p - 1))
                else:
                    t_stat = np.nan
                    p_val = np.nan
                delta_bias_shift = (
                    float(wf["delta_j"][j] - ia["delta_j"][j])
                    if (np.isfinite(wf["delta_j"][j]) and np.isfinite(ia["delta_j"][j]))
                    else np.nan
                )
                context_rev_rows.append(
                    {
                        "model_label": model_label,
                        "provider": wf["provider"],
                        "prompt_arm": prompt_arm,
                        "item": it,
                        "n_paired": n_p,
                        "mean_whole_form": _safe_float(mean_wf),
                        "mean_item_alone": _safe_float(mean_ia),
                        "delta_wf_minus_ia": _safe_float(mean_diff),
                        "paired_sd": _safe_float(sd_diff),
                        "paired_t": _safe_float(t_stat),
                        "paired_p": _safe_float(p_val),
                        "delta_bias_wf": _safe_float(wf["delta_j"][j]),
                        "delta_bias_ia": _safe_float(ia["delta_j"][j]),
                        "delta_bias_wf_minus_ia": _safe_float(delta_bias_shift),
                        "human_mean": _safe_float(human_item_means[j]),
                    }
                )

    q5_spotlight = [r for r in context_rev_rows if r["item"] == "q5"]

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    pd.DataFrame(summary_rows).to_csv(OUT_DIR / "summary_table.csv", index=False)
    pd.DataFrame(context_rev_rows).to_csv(OUT_DIR / "context_reversals.csv", index=False)
    pd.DataFrame(attr_r2_rows).to_csv(OUT_DIR / "attribute_r2.csv", index=False)
    pd.DataFrame(cov_q3_rows).to_csv(OUT_DIR / "covariance_q3.csv", index=False)

    results = {
        "meta": {
            "table": "psychotools_conspiracist",
            "irw_version": page_data["meta"]["irw_version"],
            "mirt_version_params": page_data["meta"]["mirt"],
            "n_humans": int(H.shape[0]),
            "human_mean_theta": round(human_mean_theta, 6),
            "human_sd_theta": round(human_sd_theta, 6),
            "human_sd_theta_mirt_ref": page_data["meta"]["human_sd_theta"],
            "human_unique_patterns": int(len(h_pat_counts)),
            "human_modal_share": round(float(h_pat_counts.iloc[0]) / H.shape[0], 6),
            "items": items,
            "item_text": page_data["meta"]["item_text"],
            "human_item_means": {it: round(float(m), 6) for it, m in zip(items, human_item_means)},
            "seed": SEED,
            "n_perm": n_perm,
        },
        "human_density": {
            "x": [round(float(x), 4) for x in grid_x],
            "y": [round(float(y), 6) for y in grid_y],
        },
        "human_covariance_q3": human_cov_q3,
        "summary": summary_rows,
        "attribute_r2": attr_r2_rows,
        "covariance_q3": cov_q3_rows,
        "item_bias": item_bias_rows,
        "context_reversals": context_rev_rows,
        "q5_spotlight": q5_spotlight,
        "runs": run_points,
    }
    RESULTS_JSON.write_text(json.dumps(results, indent=2), encoding="utf-8")
    return results


def main() -> None:
    p = argparse.ArgumentParser(description="Analyse prompt-arms GCBS results.")
    p.add_argument(
        "--no-ben-baseline",
        action="store_true",
        help="Do not include Ben's original neutral baseline CSV when neutral runs are missing.",
    )
    p.add_argument("--n-perm", type=int, default=2000, help="Permutations for attribute R^2 p-values.")
    args = p.parse_args()
    res = run_analysis(include_ben_baseline=not args.no_ben_baseline, n_perm=args.n_perm)
    m = res["meta"]
    print(
        f"Humans: N={m['n_humans']} mean_theta={m['human_mean_theta']:.5f} "
        f"sd_theta={m['human_sd_theta']:.5f} (mirt ref={m['human_sd_theta_mirt_ref']:.5f})"
    )
    print(
        f"Human covariance/Q3: mean_offdiag_r={res['human_covariance_q3']['mean_offdiag_r']:.4f}, "
        f"lambda1/lambda2={res['human_covariance_q3']['lambda1_lambda2']:.2f}, "
        f"mean_|Q3|={res['human_covariance_q3']['q3_mean_abs']:.4f}"
    )
    print(f"Summary rows: {len(res['summary'])}, attribute R2 rows: {len(res['attribute_r2'])}, q5 rows: {len(res['q5_spotlight'])}")
    print(f"Wrote {RESULTS_JSON} and CSVs in {OUT_DIR}")


if __name__ == "__main__":
    main()
