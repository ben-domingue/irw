"""Unit and parity tests for prompt_arms (zero paid API calls)."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

_PARENT = str(Path(__file__).resolve().parents[2])
if _PARENT not in sys.path:
    sys.path.insert(0, _PARENT)

import httpx
import numpy as np
import pandas as pd
import pytest
from scipy import stats

from prompt_arms.analyse import (
    BEN_PAGE_DATA_JSON,
    HUMAN_CACHE_CSV,
    GRMScorer,
    compute_attribute_r2,
    compute_covariance_and_q3,
    to_wide,
)
from prompt_arms.design import (
    DECLINE,
    PROMPT_ARMS_ROOT,
    SEED,
    SYSTEM_PROMPT,
    ModelSpec,
    build_profiles_df,
    build_request_specs,
    load_form,
    load_models,
    render_neutral_system_prompt,
    render_persona_system_prompt,
    render_placebo_system_prompt,
)
from prompt_arms.runner import (
    build_provider_request,
    export_irw_csvs,
    parse_provider_response,
    run_batch,
    strip_additional_properties,
)
from llmresp.forms import answer_key, render_item_alone, render_whole_form


def test_models_table_and_providers() -> None:
    models = load_models()
    assert len(models) == 9
    labels = [m.label for m in models]
    assert labels == [
        "haiku45",
        "haiku55",
        "sonnet55",
        "opus55",
        "gemini4_hydro",
        "gemini4_carbon",
        "qwen4_35b",
        "deepseek_v41",
        "glm54",
    ]
    providers = {m.provider for m in models}
    assert providers == {"anthropic", "gemini", "wiro"}
    carbon = next(m for m in models if m.label == "gemini4_carbon")
    assert carbon.input_per_mtok == 4.0
    assert carbon.output_per_mtok == 20.0


def test_wulff_cummins_prompt_rendering_and_determinism() -> None:
    assert render_neutral_system_prompt() == SYSTEM_PROMPT
    assert (
        render_persona_system_prompt(
            ideology="Conservative",
            age_words="thirty to thirty-nine",
            ethnicity="White",
            gender="Female",
            education="College",
            party="Strong Republican",
        )
        == "You are a research participant who is conservative, is aged thirty to thirty-nine, "
        "is white, is female, has college education, and identifies politically as a strong republican. "
        "You are completing a questionnaire. Answer every item."
    )
    assert (
        render_placebo_system_prompt(
            pet="a pet spider",
            breakfast="plain rice",
            colour="maroon",
            beverage="prune juice",
            hobby="gardening",
            device="a work laptop",
        )
        == "You are a research participant who has a pet spider, eats plain rice for breakfast, "
        "likes the colour maroon, drinks prune juice, enjoys gardening, and uses a work laptop. "
        "You are completing a questionnaire. Answer every item."
    )

    df1 = build_profiles_df(n=40, seed=SEED)
    df2 = build_profiles_df(n=40, seed=SEED)
    pd.testing.assert_frame_equal(df1, df2)
    assert len(df1) == 120
    for arm in ("neutral", "persona", "placebo"):
        sub = df1[df1["prompt_arm"] == arm]
        assert len(sub) == 40
        assert sub["replicate"].tolist() == list(range(1, 41))
    assert df1.loc[df1["prompt_arm"] == "neutral", "system_prompt"].nunique() == 1
    assert df1.loc[df1["prompt_arm"] == "persona", "profile_id"].nunique() == 40
    assert df1.loc[df1["prompt_arm"] == "placebo", "profile_id"].nunique() == 40


def test_schema_and_option_mapping_parity_with_llmresp() -> None:
    form = load_form()
    models = load_models()
    profiles = build_profiles_df(n=40, seed=SEED)
    reqs = build_request_specs(form, models, profiles)

    # 9 models * 3 arms * 40 replicates * (1 whole_form + 15 item_alone) = 17,280
    assert len(reqs) == 9 * 3 * 40 * 16
    cids = [r.custom_id for r in reqs]
    assert len(set(cids)) == len(cids)
    assert all(len(c) <= 64 for c in cids)

    wf_user, wf_schema = render_whole_form(form)
    ia_q1_user, ia_q1_schema = render_item_alone(form, "q1")
    sample_wf = next(r for r in reqs if r.mode == "whole_form")
    sample_ia = next(r for r in reqs if r.mode == "item_alone" and r.item == "q1")
    assert sample_wf.user_prompt == wf_user
    assert sample_wf.schema == wf_schema
    assert sample_ia.user_prompt == ia_q1_user
    assert sample_ia.schema == ia_q1_schema

    # Gemini schema strips additionalProperties without mutating original
    stripped = strip_additional_properties(wf_schema)
    assert "additionalProperties" in wf_schema
    assert "additionalProperties" not in stripped
    assert stripped["required"] == wf_schema["required"]


def test_exact_grm_eap_parity_against_mirt_240_runs() -> None:
    page_data = json.loads(BEN_PAGE_DATA_JSON.read_text(encoding="utf-8"))
    scorer = GRMScorer.from_page_data(page_data)
    runs = page_data["runs"]
    assert len(runs) == 240

    M = np.full((len(runs), len(scorer.items)), np.nan, dtype=np.float64)
    ref_thetas = np.empty(len(runs), dtype=np.float64)
    for i, run in enumerate(runs):
        ref_thetas[i] = float(run["theta"])
        for j, ch in enumerate(run["pattern"]):
            if ch != "x":
                M[i, j] = float(int(ch))

    pred_thetas = scorer.score_matrix(M)
    max_abs_diff = float(np.max(np.abs(pred_thetas - ref_thetas)))
    mean_abs_diff = float(np.mean(np.abs(pred_thetas - ref_thetas)))
    print(f"\n[GRM EAP parity] n={len(runs)} max_abs_diff={max_abs_diff:.8f} mean_abs_diff={mean_abs_diff:.8f}")
    assert max_abs_diff < 0.001

    if HUMAN_CACHE_CSV.exists():
        human_df = pd.read_csv(HUMAN_CACHE_CSV, dtype={"id": str, "item": str})
        _, H = to_wide(human_df, scorer.items)
        th_h = scorer.score_matrix(H)
        assert abs(float(np.nanstd(th_h, ddof=1)) - float(page_data["meta"]["human_sd_theta"])) < 1e-4


def test_synthetic_w1_mantel_q3_and_attribute_r2() -> None:
    page_data = json.loads(BEN_PAGE_DATA_JSON.read_text(encoding="utf-8"))
    scorer = GRMScorer.from_page_data(page_data)
    rng = np.random.default_rng(20261217)

    # 1. W1 exact shift property
    base = rng.normal(0.0, 1.0, size=1000)
    assert abs(stats.wasserstein_distance(base + 0.75, base) - 0.75) < 1e-12

    # 2. Simulate locally independent GRM responses (N=800) vs locally dependent pair (q1, q2)
    N = 800
    true_th = rng.normal(0.0, 1.0, size=N)
    logits = scorer.a[None, :, None] * (true_th[:, None, None] - scorer.b[None, :, :])
    p_star = 1.0 / (1.0 + np.exp(-logits))
    J = scorer.n_items
    probs = np.empty((N, J, 5), dtype=np.float64)
    probs[:, :, 0] = 1.0 - p_star[:, :, 0]
    for k in range(1, 4):
        probs[:, :, k] = p_star[:, :, k - 1] - p_star[:, :, k]
    probs[:, :, 4] = p_star[:, :, 3]
    cdf = np.cumsum(probs, axis=2)
    u = rng.random((N, J, 1))
    Y_indep = (u > cdf).sum(axis=2).astype(np.float64)
    Y_indep = np.clip(Y_indep, 0, 4)

    th_est = scorer.score_matrix(Y_indep)
    R_ref = pd.DataFrame(Y_indep).corr().to_numpy()
    cov_indep = compute_covariance_and_q3(Y_indep, th_est, scorer, R_ref)
    assert cov_indep["mantel_r"] > 0.999
    assert cov_indep["q3_mean_abs"] < 0.12

    # Inject strong local dependence between q1 and q2 by copying q1 into q2 on 80% of rows
    Y_ld = Y_indep.copy()
    mask = rng.random(N) < 0.80
    Y_ld[mask, 1] = Y_ld[mask, 0]
    th_ld = scorer.score_matrix(Y_ld)
    cov_ld = compute_covariance_and_q3(Y_ld, th_ld, scorer, R_ref)
    assert cov_ld["q3_max_abs"] > 0.45
    assert cov_ld["q3_max_abs"] > cov_indep["q3_max_abs"] + 0.25

    # 3. Attribute R^2: strong signal on persona demographics vs pure noise on placebo
    profiles = build_profiles_df(n=40, seed=SEED)
    pers = profiles[profiles["prompt_arm"] == "persona"].sort_values("replicate")
    signal_theta = (
        pers["ideology"].map({"conservative": 1.2, "moderate": 0.0, "liberal": -1.1}).to_numpy(dtype=np.float64)
        + rng.normal(0.0, 0.2, size=40)
    )
    res_sig = compute_attribute_r2(
        signal_theta, list(range(1, 41)), "persona", profiles, n_perm=500, seed=SEED
    )
    assert res_sig["r2"] > 0.85
    assert res_sig["adj_r2"] > 0.70
    assert res_sig["perm_p"] < 0.01
    assert res_sig["marginal_r2"]["ideology"] > 0.80

    noise_theta = rng.normal(0.0, 1.0, size=40)
    res_noise = compute_attribute_r2(
        noise_theta, list(range(1, 41)), "placebo", profiles, n_perm=500, seed=SEED
    )
    assert res_noise["perm_p"] > 0.05


def test_runner_providers_retries_budget_cap_resumability_and_export(tmp_path: Path) -> None:
    form = load_form()
    profiles = build_profiles_df(n=40, seed=SEED)
    wf_answers = {answer_key(k, len(form.items)): "probably not true" for k in range(1, len(form.items) + 1)}
    wf_answers["item_05"] = DECLINE

    models = [
        ModelSpec("haiku45", "anthropic", "claude-haiku-4-5", "none", "", 512, 3, 1.0, 5.0),
        ModelSpec("gemini4_hydro", "gemini", "gemini-4-hydrogen", "low", "", 2048, 3, 1.5, 7.5),
        ModelSpec("qwen4_35b", "wiro", "alibaba/qwen-4-35b-a3b", "none", "", 512, 3, 0.06, 0.36),
    ]
    fake_env = {
        "ANTHROPIC_API_KEY": "test-anthropic-key",
        "GEMINI_API_KEY": "test-gemini-key",
        "WIRO_API_KEY": "test-wiro-key",
        "WIRO_API_SECRET": "test-wiro-secret",
    }

    reqs = build_request_specs(form, models, profiles, prompt_arms=("persona",), modes=("whole_form",))
    assert len(reqs) == 9

    # Check request builders across all 3 providers
    for r in reqs[:1]:
        u, h, b = build_provider_request(r, env=fake_env)
        assert "anthropic.com" in u and h["x-api-key"] == "test-anthropic-key"
        assert "output_config" in b
    for r in reqs[3:4]:
        u, h, b = build_provider_request(r, env=fake_env)
        assert "generativelanguage.googleapis.com" in u and h["x-goog-api-key"] == "test-gemini-key"
        assert "additionalProperties" not in b["generationConfig"]["responseJsonSchema"]
        assert b["generationConfig"]["thinkingConfig"] == {"thinkingLevel": "LOW"}
    for r in reqs[6:7]:
        u, h, b = build_provider_request(r, env=fake_env)
        assert "llm.wiro.ai" in u and h["Authorization"] == "Bearer test-wiro-key:test-wiro-secret"
        assert b["response_format"]["json_schema"]["strict"] is True

    # Mock transport: simulate 1 transient 429 + 1 invalid JSON before success, plus thoughts tokens & wiro cost
    call_counts = {"anthropic": 0, "gemini": 0, "wiro": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if "anthropic.com" in url:
            call_counts["anthropic"] += 1
            if call_counts["anthropic"] == 1:
                return httpx.Response(429, text="rate limited")
            if call_counts["anthropic"] == 2:
                return httpx.Response(
                    200,
                    json={
                        "stop_reason": "end_turn",
                        "content": [{"type": "text", "text": "not valid json"}],
                        "usage": {"input_tokens": 100, "output_tokens": 20},
                    },
                )
            return httpx.Response(
                200,
                json={
                    "stop_reason": "end_turn",
                    "content": [{"type": "text", "text": json.dumps(wf_answers)}],
                    "usage": {"input_tokens": 500, "output_tokens": 200},
                },
            )
        if "generativelanguage.googleapis.com" in url:
            call_counts["gemini"] += 1
            return httpx.Response(
                200,
                json={
                    "candidates": [
                        {
                            "finishReason": "STOP",
                            "content": {
                                "parts": [
                                    {"text": "internal thought", "thought": True},
                                    {"text": json.dumps(wf_answers)},
                                ]
                            },
                        }
                    ],
                    "usageMetadata": {
                        "promptTokenCount": 500,
                        "candidatesTokenCount": 150,
                        "thoughtsTokenCount": 350,
                    },
                },
            )
        if "llm.wiro.ai" in url:
            call_counts["wiro"] += 1
            return httpx.Response(
                200,
                json={
                    "choices": [
                        {
                            "finish_reason": "stop",
                            "message": {"content": json.dumps(wf_answers)},
                        }
                    ],
                    "usage": {
                        "prompt_tokens": 500,
                        "completion_tokens": 180,
                        "cost": 0.0025,
                    },
                },
            )
        raise AssertionError(f"Unexpected URL: {url}")

    transport = httpx.MockTransport(handler)
    raw_dir = tmp_path / "raw"
    data_dir = tmp_path / "data"

    # Run with workers=1 and budget cap that allows Wiro ($0.0025/req) only 2 requests under cap=$0.004!
    summary1 = run_batch(
        reqs,
        raw_dir=raw_dir,
        workers=1,
        max_usd=0.004,
        transport=transport,
        env=fake_env,
        sleep_fn=lambda _: None,
    )
    # Anthropic: ~0.0015/req -> 2 reqs = 0.0031 (plus invalid json 0.0002 = 0.0033), 3rd crosses cap (0.0048), all 3 or 2 run
    # Gemini: (500*1.5 + 500*7.5)/1e6 = 0.0045 -> 1st req already crosses 0.004 so 2nd & 3rd MUST be skipped by budget cap!
    # Wiro: 0.0025/req -> 1st = 0.0025, 2nd = 0.0050 >= 0.004 -> 3rd MUST be skipped!
    assert summary1["skipped_budget"] >= 3
    assert call_counts["gemini"] == 1
    assert call_counts["wiro"] == 2

    # Verify Gemini thoughtsTokenCount was counted in output_tokens & cost
    gem_lines = [json.loads(l) for l in (raw_dir / "gemini4_hydro__results.jsonl").read_text().splitlines()]
    assert len(gem_lines) == 1
    assert gem_lines[0]["usage"]["thoughts_tokens"] == 350
    assert gem_lines[0]["usage"]["output_tokens"] == 500
    assert abs(gem_lines[0]["cost_usd"] - ((500 * 1.5 + 500 * 7.5) / 1e6)) < 1e-8

    # Verify Wiro used usage["cost"] directly
    wiro_lines = [json.loads(l) for l in (raw_dir / "qwen4_35b__results.jsonl").read_text().splitlines()]
    assert len(wiro_lines) == 2
    assert abs(wiro_lines[0]["cost_usd"] - 0.0025) < 1e-8

    # Resumability test: raise max_usd to 10.0 and re-run -> only previously skipped requests run!
    calls_before = dict(call_counts)
    summary2 = run_batch(
        reqs,
        raw_dir=raw_dir,
        workers=1,
        max_usd=10.0,
        transport=transport,
        env=fake_env,
        sleep_fn=lambda _: None,
    )
    assert summary2["skipped_already_done"] == summary1["succeeded"]
    assert summary2["succeeded"] == len(reqs) - summary1["succeeded"]
    assert call_counts["gemini"] == calls_before["gemini"] + 2
    assert call_counts["wiro"] == calls_before["wiro"] + 1

    # Third run: everything already done -> zero HTTP calls!
    calls_before_3 = dict(call_counts)
    summary3 = run_batch(
        reqs,
        raw_dir=raw_dir,
        workers=1,
        max_usd=10.0,
        transport=transport,
        env=fake_env,
        sleep_fn=lambda _: None,
    )
    assert summary3["skipped_already_done"] == len(reqs)
    assert summary3["submitted"] == 0
    assert call_counts == calls_before_3

    # Export IRW CSVs and verify columns, values, and refusal logging for q5=DECLINE
    long_df, usage_df, refusals_df = export_irw_csvs(form, models, raw_dir=raw_dir, data_dir=data_dir)
    expected_cols = {
        "id",
        "item",
        "resp",
        "cov_model",
        "cov_provider",
        "cov_prompt_arm",
        "cov_mode",
        "cov_arm",
        "cov_replicate",
        "cov_profile_id",
    }
    assert expected_cols.issubset(set(long_df.columns))
    assert len(long_df) == 9 * 15
    assert long_df.loc[long_df["item"] == "q5", "resp"].isna().all()
    assert (long_df.loc[long_df["item"] != "q5", "resp"] == 1).all()
    assert len(refusals_df) == 9
    assert (refusals_df["reason"] == "declined").all()
    assert len(usage_df) == 3


def test_decline_rates_in_report_match_refusals() -> None:
    """The decline rates printed in report.html are the ones in the refusal rows (600 answers per cell)."""
    base = Path(__file__).resolve().parents[1]
    ref = pd.read_csv(base / "data" / "psychotools_conspiracist__prompt_arms_refusals.csv")
    n = ref[ref.reason == "declined"].groupby(["cov_model_label", "cov_mode", "cov_prompt_arm"]).size()
    pct = lambda m, mode, arm: f"{100 * n.get((m, mode, arm), 0) / 600:.1f}%"  # noqa: E731
    page = (base / "report.html").read_text(encoding="utf-8")
    models = ["gemini4_carbon", "gemini4_hydro", "qwen4_35b"]
    assert "in whole form: " + ", ".join(f"{m} {pct(m, 'whole_form', 'neutral')}" for m in models) in page
    assert "declines are " + ", ".join(
        f"{m} {pct(m, 'item_alone', 'persona')} / {pct(m, 'item_alone', 'placebo')}"
        for m in models if m != "qwen4_35b") + "." in page  # Qwen never saw most of these prompts


def test_no_ai_credit_or_secrets_in_prompt_arms_code() -> None:
    forbidden = ("co-authored-by: claude", "generated with claude", "claude-session", "sk-ant-", "aiza")
    for path in PROMPT_ARMS_ROOT.rglob("*"):
        if path.is_dir() or "raw" in path.parts or "__pycache__" in path.parts or path.name == "test_prompt_arms.py":
            continue
        if path.suffix in (".py", ".csv", ".html", ".md", ".json"):
            text = path.read_text(encoding="utf-8", errors="ignore").lower()
            for token in forbidden:
                assert token not in text, f"Forbidden string {token!r} found in {path}"
