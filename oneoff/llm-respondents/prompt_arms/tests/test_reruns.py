"""Tests of the two reruns with invented answers (no network, no key)."""
from __future__ import annotations

import fcntl
import itertools
import json
import os
import signal
import socket
import sys
import time
from collections import Counter
from dataclasses import replace
from pathlib import Path

_PARENT = str(Path(__file__).resolve().parents[2])
if _PARENT not in sys.path:
    sys.path.insert(0, _PARENT)

import httpx
import pandas as pd
import pytest

from prompt_arms import reruns, reversals
from prompt_arms.design import DECLINE, OUT_DIR, PARENT_ROOT, build_request_specs, load_form, load_models

ENV = {"ANTHROPIC_API_KEY": "test", "WIRO_API_KEY": "test", "WIRO_API_SECRET": "test"}


@pytest.fixture(scope="module")
def plan() -> list[reruns.Planned]:
    return reruns.build_plan()


def _first_option(request: httpx.Request) -> httpx.Response:
    """Invented model: always answers with the option listed first."""
    body = json.loads(request.content)
    anthropic = "anthropic" in request.url.host
    holder = body["output_config"]["format"] if anthropic else body["response_format"]["json_schema"]
    text = json.dumps({k: v["enum"][0] for k, v in holder["schema"]["properties"].items()})
    if anthropic:
        payload = {"content": [{"type": "text", "text": text}], "stop_reason": "end_turn",
                   "usage": {"input_tokens": 500, "output_tokens": 20}}
    else:
        payload = {"choices": [{"message": {"content": text}, "finish_reason": "stop"}],
                   "usage": {"prompt_tokens": 500, "completion_tokens": 20}}
    return httpx.Response(200, json=payload)


def _run(plan, raw_dir, **kw):
    kw.setdefault("transport", httpx.MockTransport(_first_option))
    return reruns.run_plan(plan, raw_dir=raw_dir, env=ENV, sleep_fn=lambda _: None, **kw)


def test_counts(plan) -> None:
    n = Counter((p.run, p.spec.mode) for p in plan)
    assert n == {("deepseek", "whole_form"): 120, ("reversals", "item_alone"): 1920, ("reversals", "whole_form"): 480}
    assert len({p.spec.custom_id for p in plan}) == len(plan) == 2520
    limits = {p.spec.model.label: p.spec.model.max_tokens for p in plan}
    assert limits == {"deepseek_v41": 4096, "sonnet55": 2048, "haiku55": 2048, "glm54": 1024, "qwen4_35b": 512}


def test_orders_are_balanced_and_shared(plan) -> None:
    cells: dict[tuple, Counter] = {}
    by_pair: dict[tuple, set] = {}
    for p in plan:
        if p.run != "reversals":
            assert p.option_order == "printed"
            continue
        s = p.spec
        cells.setdefault((s.model.label, s.prompt_arm, s.mode, s.item), Counter())[p.option_order] += 1
        by_pair.setdefault((s.prompt_arm, s.replicate), set()).add(p.option_order)
    assert len(cells) == 4 * 3 * 5
    assert all(c == {"printed": 20, "reversed": 20} for c in cells.values())
    assert all(len(v) == 1 for v in by_pair.values())  # same for every model, item and mode
    assert reruns.order_assignment() == reruns.order_assignment()
    assert reruns.order_assignment(1) != reruns.order_assignment()


def test_prompts_are_december_except_for_the_option_order(plan) -> None:
    form = load_form()
    profiles = reruns.load_profiles()
    december = {s.custom_id: s for s in build_request_specs(form, load_models(), profiles)}
    scale = form.options["q5"]
    for p in plan:
        new, old = p.spec, december[p.spec.custom_id]
        assert (new.system_prompt, new.profile_id, new.item) == (old.system_prompt, old.profile_id, old.item)
        if p.option_order == "printed":
            assert (new.user_prompt, new.prompt_hash) == (old.user_prompt, old.prompt_hash)
            assert json.dumps(new.schema) == json.dumps(old.schema)
            continue
        # turning the three lists back gives the December request exactly
        undone = new.user_prompt
        head = "Definitely true; Probably true; Not sure/cannot decide; Probably not true; Definitely not true"
        assert head in undone and "; ".join(reversed(scale)) in undone
        undone = undone.replace(head, "; ".join(reversed(head.split("; "))))
        undone = undone.replace("; ".join(reversed(scale)), "; ".join(scale))
        assert undone == old.user_prompt
        for key, prop in new.schema["properties"].items():
            assert prop["enum"] == old.schema["properties"][key]["enum"][:-1][::-1] + [DECLINE]
        schema = json.loads(json.dumps(new.schema))
        for key in schema["properties"]:
            schema["properties"][key] = old.schema["properties"][key]
        assert json.dumps(schema) == json.dumps(old.schema)
    # the December baseline prompt on disk is still what gets rendered
    committed = (PARENT_ROOT / "prompts" / form.table / "whole_form.txt").read_text(encoding="utf-8")
    assert next(p.spec for p in plan if p.run == "deepseek").user_prompt in committed
    assert (OUT_DIR / "profiles_design.csv").exists()


def test_run_maps_back_resumes_and_analyses(plan, tmp_path, capsys) -> None:
    summary = _run(plan, tmp_path)
    assert summary["succeeded"] == 2520 and summary["errored"] == 0 and summary["spent_usd"] < 5
    again = _run(plan, tmp_path)
    assert again["already_done"] == 2520 and again["succeeded"] == 0

    raw = (tmp_path / "glm54__raw.jsonl").read_text(encoding="utf-8")
    assert "Bearer" not in raw and '"request"' in raw
    rec = json.loads((tmp_path / "glm54__results.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert rec["option_order"] in ("printed", "reversed") and rec["prompt_hash"]

    long_df = reversals.load_rerun(tmp_path)
    four = long_df[long_df["cov_model_label"].isin(reruns.REVERSAL_MODELS)]
    # "first listed" is resp 0 in the printed order and resp 4 in the reversed one
    assert set(zip(four["cov_option_order"], four["resp"])) == {("printed", 0), ("reversed", 4)}

    table = reversals.reversal_table(long_df, reruns.REVERSAL_MODELS, reruns.ITEMS)
    assert len(table) == 4 * 3 * 4 * 3 and (table["shift"] == 0).all()
    by_order = table.set_index("order")
    assert (by_order.loc["printed", "wf_fixed"] == 0).all() and (by_order.loc["reversed", "ia_fixed"] == 4).all()
    assert by_order.loc["all", "wf_fixed"].isna().all() and (by_order.loc["all", "n_pairs"] == 40).all()

    reversals.main(["--raw", str(tmp_path), "--data", str(tmp_path), "--out", str(tmp_path)])
    out = pd.read_csv(tmp_path / "reruns_reversals.csv")
    assert {"dec_shift", "shift", "order"} <= set(out.columns)
    assert len(pd.read_csv(tmp_path / "reruns_deepseek.csv")) == 45
    assert "reversals, persona prompt" in capsys.readouterr().out


def test_cap_is_never_passed(plan, tmp_path) -> None:
    first = _run(plan, tmp_path, cap_usd=0.05)
    assert 0 < first["succeeded"] < len(plan) and first["spent_usd"] <= 0.05
    second = _run(plan, tmp_path, cap_usd=0.05)
    assert second["spent_usd"] <= 0.05

    def timeout(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("invented", request=request)

    # a sent request without a reply may be billed: at most 3 tries, all counted
    sonnet = [p for p in plan if p.spec.model.label == "sonnet55"][:30]
    dead = _run(sonnet, tmp_path / "dead", cap_usd=0.5, transport=httpx.MockTransport(timeout))
    assert 0 < dead["spent_usd"] <= 0.5 and dead["not_sent"] > 0
    lines = (tmp_path / "dead" / "sonnet55__raw.jsonl").read_text(encoding="utf-8").splitlines()
    assert all(len(json.loads(x)["tries"]) == 3 for x in lines)


def _sonnet(plan, n: int) -> list:
    return [p for p in plan if p.spec.model.label == "sonnet55"][:n]


def _records(raw_dir, label: str = "sonnet55") -> list[dict]:
    return reruns.read_jsonl(raw_dir / f"{label}__results.jsonl")


@pytest.mark.parametrize("fault", ["null_usage", "null_choice", "decoding_error"])
def test_one_odd_reply_loses_no_record(plan, tmp_path, fault) -> None:
    calls = itertools.count()
    label = "glm54" if fault == "null_choice" else "sonnet55"
    batch = [p for p in plan if p.spec.model.label == label][:12]

    def one_bad(request: httpx.Request) -> httpx.Response:
        if next(calls) != 3:
            return _first_option(request)
        if fault == "decoding_error":
            raise httpx.DecodingError("invented", request=request)
        if fault == "null_choice":
            return httpx.Response(200, json={"choices": [None], "usage": None})
        return httpx.Response(200, json={"content": [], "stop_reason": "end_turn", "usage": None})

    summary = _run(batch, tmp_path, transport=httpx.MockTransport(one_bad))
    records = _records(tmp_path, label)
    assert len(records) == 12 and (summary["succeeded"], summary["errored"]) == (11, 1)
    bad = [r for r in records if r["error"]]
    assert bad[0]["error"] == ("DecodingError" if fault == "decoding_error" else "AttributeError")
    assert bad[0]["unpriced_usd"] > 0 and bad[0]["answers"] == {}
    again = _run(batch, tmp_path)
    assert again["already_done"] == 11 and again["succeeded"] == 1
    assert again["spent_usd"] > bad[0]["unpriced_usd"]


@pytest.mark.parametrize("reply", ["not json", '{"content": [], "stop_reason": "end_turn"}'])
def test_replies_without_usage_count_against_the_cap(plan, tmp_path, reply) -> None:
    calls = itertools.count()

    def unreadable(request: httpx.Request) -> httpx.Response:
        next(calls)
        return httpx.Response(200, text=reply)

    first = _run(_sonnet(plan, 120), tmp_path, cap_usd=0.5, transport=httpx.MockTransport(unreadable))
    assert 0 < first["spent_usd"] <= 0.5 and first["not_sent"] > 0
    sent = next(calls)
    assert sent == 3 * first["errored"]
    second = _run(_sonnet(plan, 120), tmp_path, cap_usd=0.5, transport=httpx.MockTransport(unreadable))
    assert second["spent_usd"] <= 0.5


@pytest.mark.parametrize("error", [httpx.ConnectError, httpx.ConnectTimeout, httpx.PoolTimeout])
def test_dead_connection_costs_nothing(plan, tmp_path, error) -> None:
    def dead(request: httpx.Request) -> httpx.Response:
        raise error("invented", request=request)

    batch = _sonnet(plan, 70)
    first = _run(batch, tmp_path, transport=httpx.MockTransport(dead))
    # nothing is booked, and the run stops after the first wave instead of trying all 70
    assert first["spent_usd"] == 0 and first["errored"] == 12 and first["not_sent"] == 58
    second = _run(batch, tmp_path)
    assert second["succeeded"] == 70 and second["errored"] == 0


@pytest.mark.parametrize("status", [401, 400, 402])
def test_refused_key_or_empty_account_stops_after_one_wave(plan, tmp_path, capsys, status) -> None:
    calls = itertools.count()

    def refused(request: httpx.Request) -> httpx.Response:
        next(calls)
        return httpx.Response(status, json={"error": {"message": "invented"}})

    first = _run(plan, tmp_path, transport=httpx.MockTransport(refused))
    assert next(calls) == first["errored"] == 12 and first["spent_usd"] == 0
    assert first["not_sent"] == len(plan) - 12
    assert f"every request of a wave failed (http_{status}" in capsys.readouterr().out


@pytest.mark.parametrize("status,booked", [(504, True), (500, True), (503, False), (429, False)])
def test_gateway_errors_may_be_billed_overload_is_not(plan, tmp_path, status, booked) -> None:
    calls = itertools.count()

    def sometimes(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status) if next(calls) % 4 == 0 else _first_option(request)

    summary = _run(_sonnet(plan, 24), tmp_path, transport=httpx.MockTransport(sometimes))
    assert summary["succeeded"] == 24
    assert (sum(r["unpriced_usd"] for r in _records(tmp_path)) > 0) is booked


def test_reply_with_an_unreadable_cost_is_charged_at_the_ceiling(plan, tmp_path) -> None:
    def odd_cost(request: httpx.Request) -> httpx.Response:
        data = _first_option(request).json()
        data["usage"]["cost"] = "n/a"
        return httpx.Response(200, json=data)

    glm = [p for p in plan if p.spec.model.label == "glm54"][:3]
    _run(glm, tmp_path, transport=httpx.MockTransport(odd_cost))
    assert all(r["unpriced_usd"] > 0 for r in _records(tmp_path, "glm54"))


def test_ctrl_c_keeps_every_paid_reply(plan, tmp_path) -> None:
    calls = itertools.count(1)

    def slow(request: httpx.Request) -> httpx.Response:
        last = next(calls) == 12  # the whole first wave is in flight
        time.sleep(0.2)
        if last:  # after the sleep: the main thread is out of pool.submit and waits for replies
            os.kill(os.getpid(), signal.SIGINT)
        time.sleep(0.1)
        return _first_option(request)

    before = signal.signal(signal.SIGINT, signal.default_int_handler)  # a background shell ignores SIGINT
    try:
        with pytest.raises(KeyboardInterrupt):
            _run(_sonnet(plan, 40), tmp_path, transport=httpx.MockTransport(slow))
    finally:
        signal.signal(signal.SIGINT, before)
    assert len(_records(tmp_path)) == next(calls) - 1 == 12
    assert _run(_sonnet(plan, 40), tmp_path)["already_done"] == 12


def test_earlier_failures_go_last(plan, tmp_path) -> None:
    # persona: every replicate has its own profile, so no two requests have the same body
    batch = [p for p in plan if p.spec.model.label == "sonnet55" and p.spec.prompt_arm == "persona"][:36]
    bad = {p.spec.custom_id for p in batch[:13]}
    prompts = {json.dumps(reruns.build_provider_request(p.spec, env=ENV)[2]) for p in batch[:13]}

    def some_always_fail(request: httpx.Request) -> httpx.Response:
        same = json.dumps(json.loads(request.content)) in prompts
        return httpx.Response(400, json={}) if same else _first_option(request)

    transport = httpx.MockTransport(some_always_fail)
    first = _run(batch, tmp_path, transport=transport)
    assert first["errored"] == 12 and first["not_sent"] == 24  # the first wave holds only bad ones
    _run(batch, tmp_path, transport=transport)
    done = {r["custom_id"] for r in _records(tmp_path) if r["error"] is None}
    assert done >= {p.spec.custom_id for p in batch} - bad  # the restart gets past them


def test_a_second_run_is_refused(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(reruns, "RERUN_RAW", tmp_path)
    monkeypatch.setattr(reruns, "run_plan", lambda plan: pytest.fail("a second run started"))
    before = signal.getsignal(signal.SIGTERM)
    try:
        with open(tmp_path / ".lock", "w") as held:
            fcntl.flock(held, fcntl.LOCK_EX)
            with pytest.raises(SystemExit, match="another run"):
                reruns.main(["--run"])
    finally:
        signal.signal(signal.SIGTERM, before)


def test_half_written_line_does_not_block_a_restart(plan, tmp_path, capsys) -> None:
    batch = _sonnet(plan, 6)
    _run(batch[:3], tmp_path)
    path = tmp_path / "sonnet55__results.jsonl"
    with open(path, "a", encoding="utf-8") as fh:
        fh.write('{"custom_id": "cut off')  # no newline: the write was interrupted
    summary = _run(batch, tmp_path)
    assert (summary["already_done"], summary["succeeded"]) == (3, 3)
    assert "skipped a broken line" in capsys.readouterr().out
    assert len(_records(tmp_path)) == 6
    assert len(reversals.load_rerun(tmp_path)["id"]) > 0  # the export reads past it too


def test_december_subsets_are_the_rerun_replicates() -> None:
    december = reversals.load_december()
    table = reversals.reversal_table(december, reruns.REVERSAL_MODELS, reruns.ITEMS)
    assert set(table["order"]) == {"all", "printed", "reversed"}
    cell = table.set_index(["model", "arm", "item", "order"]).sort_index().loc[("glm54", "persona", "q14")]
    assert (cell.loc["printed", "n_pairs"], cell.loc["reversed", "n_pairs"]) == (20, 20)
    assert (round(cell.loc["printed", "shift"], 2), round(cell.loc["reversed", "shift"], 2)) == (0.20, 0.75)

    merged = reversals.with_december(table, table.drop(columns=["wf_fixed", "ia_fixed"]).assign(
        wf_fixed=pd.NA, ia_fixed=pd.NA))
    assert (merged["shift"] == merged["dec_shift"]).all()  # merged order by order
    counts = reversals.fixed_counts(merged)
    assert counts.loc[("sonnet55", "neutral", "printed"), "items"] == 4
    assert {"dec_item_alone", "item_alone", "dec_whole_form", "whole_form"} <= set(counts.columns)


def test_order_effect_with_known_answers(plan, tmp_path, capsys) -> None:
    """Whole form: 3 when printed, 1 when reversed; alone: always 1. So the shifts are +2 and 0."""
    form = load_form()
    text = {v: k for k, v in form.option_resp["q5"].items()}
    calls = itertools.count()

    def model(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        props = body["output_config"]["format"]["schema"]["properties"]
        listed = [o.lower() for o in next(iter(props.values()))["enum"]]
        printed = listed.index(text[0].lower()) == 0
        whole = len(props) > 1
        answer = text[3 if whole and printed else 1]
        if not whole and next(calls) == 0:
            answer = DECLINE
        exact = {k: next(o for o in v["enum"] if o.lower() == answer.lower()) for k, v in props.items()}
        return httpx.Response(200, json={
            "content": [{"type": "text", "text": json.dumps(exact)}], "stop_reason": "end_turn",
            "usage": {"input_tokens": 500, "output_tokens": 20}})

    sonnet = [p for p in plan if p.spec.model.label == "sonnet55" and p.spec.prompt_arm == "neutral"]
    _run(sonnet, tmp_path, workers=1, transport=httpx.MockTransport(model))
    december, rerun = reversals.load_december(), reversals.load_rerun(tmp_path)
    table = reversals.reversal_table(rerun, ["sonnet55"], reruns.ITEMS)
    by_order = table.set_index("order")
    assert (by_order.loc["printed", "shift"] == 2).all() and (by_order.loc["reversed", "shift"] == 0).all()
    assert table["ia_lost"].sum() == 2 and table["wf_lost"].sum() == 0  # one decline: its order and 'all'
    assert set(by_order.loc["printed", "wf_top"]) == {"3 (20/20)"}
    assert "1 (19/20)" in set(table["ia_top"]) and table["ia_fixed"].isna().sum() == 2

    effects = reversals.order_effects(december, rerun, ["sonnet55"], reruns.ITEMS).set_index("item")
    assert list(effects.index) == list(reruns.ITEMS)  # form order, not q10 before q5
    assert effects.loc["q5", "reversed_minus_printed"] == -2
    # December's q5 shift was +2.00 in every replicate, so nothing is left to subtract
    assert effects.loc["q5", "order_effect"] == -2 and effects.loc["q5", "se"] == 0

    reversals.main(["--raw", str(tmp_path), "--data", str(tmp_path), "--out", str(tmp_path)])
    out = capsys.readouterr().out
    assert "How to read the tables" in out and "order effect on the shift, neutral" in out and "<NA>" not in out


def test_deepseek_failures_december_and_rerun(plan, tmp_path, capsys) -> None:
    calls = itertools.count()

    def one_cut_off(request: httpx.Request) -> httpx.Response:
        if next(calls) != 0:
            return _first_option(request)
        return httpx.Response(200, json={
            "choices": [{"message": {"content": '{"'}, "finish_reason": "length"}],
            "usage": {"prompt_tokens": 500, "completion_tokens": 4096}})

    seek = [p for p in plan if p.run == "deepseek"]
    _run(seek, tmp_path, transport=httpx.MockTransport(one_cut_off))
    table = reversals.deepseek_failures(
        reversals.load_december(), reversals.load_rerun(tmp_path), tmp_path
    ).set_index("arm")
    assert list(table["dec_failed_records"]) == [7, 7, 0] and list(table["dec_no_answer"]) == [1, 2, 0]
    assert table["dec_cut_off"].sum() == 47 and table["cut_off"].sum() == 1
    assert table["failed_records"].sum() == 0 and table["no_answer"].sum() == 0
    assert list(table["forms_sent"]) == [40, 40, 40]

    reversals.main(["--raw", str(tmp_path), "--data", str(tmp_path), "--out", str(tmp_path)])
    out = capsys.readouterr().out
    assert "dec_n_pairs" in out and "cut off at least once" in out


def test_dropped_system_prompt_shows_in_the_token_counts(tmp_path) -> None:
    def rec(arm: str, tokens: int, item: str = "q5") -> str:
        return json.dumps({"model_label": "qwen4_35b", "mode": "item_alone", "item": item, "option_order": "printed",
                           "prompt_arm": arm, "usage": {"input_tokens": tokens}})

    lines = [rec("neutral", 280), rec("persona", 280), rec("persona", 320), rec("placebo", 281, "q10")]
    (tmp_path / "qwen4_35b__results.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    table = reversals.billed_like_neutral(tmp_path).set_index("arm")
    assert list(table.loc["persona", ["billed_like_neutral", "requests"]]) == [1, 2]
    assert table.loc["placebo", "billed_like_neutral"] == 0


def test_missing_key_stops_before_any_call(plan, tmp_path) -> None:
    def fail(request: httpx.Request) -> httpx.Response:
        raise AssertionError("a request was sent")

    with pytest.raises(RuntimeError, match="WIRO"):
        reruns.run_plan(plan, raw_dir=tmp_path, env={"ANTHROPIC_API_KEY": "test"},
                        transport=httpx.MockTransport(fail))


def test_dry_run_needs_no_key_and_no_network(monkeypatch, capsys) -> None:
    def no_network(*a, **k):
        raise AssertionError("network used in the dry run")

    monkeypatch.setattr(socket.socket, "connect", no_network)
    monkeypatch.setattr(socket, "getaddrinfo", no_network)
    monkeypatch.setattr(httpx.Client, "send", no_network)
    for name in ENV:
        monkeypatch.delenv(name, raising=False)
    reruns.main([])
    out = capsys.readouterr().out
    assert "DRY RUN" in out and "total: 2520 requests" in out
    # the December cost of the same requests is what Ben got from the logs
    cost = reruns.cost_table(reruns.build_plan()).groupby("run")["december_usd"].sum()
    assert (round(cost["reversals"], 2), round(cost["deepseek"], 2)) == (1.78, 0.13)


def test_december_alone_reproduces_the_issue_numbers(tmp_path) -> None:
    table = reversals.reversal_table(reversals.load_december(), reruns.REVERSAL_MODELS, reruns.ITEMS)
    shift = table[(table["order"] == "all") & (table["model"] == "sonnet55")].set_index(["arm", "item"])["shift"]
    # abs=0.0051: several of these are exact ties (19/40 = 0.475), printed as 0.47 or 0.48
    assert [shift[("neutral", i)] for i in ("q5", "q10", "q12")] == pytest.approx([2.00, 1.88, 2.00], abs=0.0051)
    assert [shift[("persona", i)] for i in ("q5", "q10", "q12")] == pytest.approx([0.47, -0.03, -0.48], abs=0.0051)

    published = pd.read_csv(OUT_DIR / "context_reversals.csv")
    mine = table[table["order"] == "all"].merge(
        published, left_on=["model", "arm", "item"], right_on=["model_label", "prompt_arm", "item"]
    )
    assert len(mine) == 48
    assert (mine["shift"] - mine["delta_wf_minus_ia"]).abs().max() < 1e-9

    empty = tmp_path / "none"
    reversals.main(["--raw", str(empty), "--data", str(tmp_path), "--out", str(tmp_path)])
    assert (tmp_path / "reversals_december.csv").exists()


def test_code_word_requests_are_a_balanced_two_by_two() -> None:
    from prompt_arms import wiro_codeword as wc

    reqs = wc.requests()
    assert Counter((r["place"], r["answer_format"]) for r in reqs) == {
        (p, f): 10 for p in ("system", "user") for f in (True, False)}
    for r in reqs:
        system, user = (m["content"] for m in r["body"]["messages"])
        assert (r["word"] in system, r["word"] in user) == (r["place"] == "system", r["place"] == "user")
        assert ("response_format" in r["body"]) is r["answer_format"]
