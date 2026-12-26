# Prompt-Arm Psychometrics & IRW `word_norms` Ceilings (#1715)

**Date:** 2026-12-18 · **Base branch:** `oneoff/llm-respondents` (`f2e4c75f`) · **Report:** `report.html`

This extension adds three pieces directly addressing the two open questions raised on `ben-domingue/irw#1715` following Wulff & Cummins (2026-12-17, *"Silicon Samples Are a Crowd of Prompts, Not a Sample of People"*):

1. **IRW `word_norms` split-half ceilings (`word_norms/`):** Rater-level split-half reliability (`r_half`, Spearman-Brown `r_sb`, attenuation ceiling `sqrt(r_sb)`), within-word variance share `1 - ICC(1)`, and PsychNorms 1,000-word overlap across all 16 IRW `word_norms` tables (58 table-dimensions, 20,999,985 rows read anonymously from Redivis `datapages`).
2. **`brysbaert_2014_concreteness` rater-dispersion bridge (`brysbaert_dispersion.py`):** Zero-API-cost pairing of Wulff & Cummins's 120-prompt `persona` and `placebo` response banks (4 open-weight models) directly against 1.66M trial-level human ratings and demographic covariates (`cov_age`, `cov_gender`, `cov_education`) in IRW `brysbaert_2014_concreteness`.
3. **GCBS 9-model × 2×3 prompt-arm IRT study (`design.py`, `runner.py`, `analyse.py`, `build_report.py`):** Extends `oneoff/llm-respondents` on `psychotools_conspiracist` (IRW v485, $N = 2{,}449$ humans, identical `mirt 1.46.1` GRM parameters; EAP parity `max_abs_diff = 5.6e-6` across all 240 baseline runs) across 9 models from 5 families (Anthropic, Google Gemini 4, Alibaba Qwen 4, DeepSeek V4.1, Zhipu GLM-5.4), 3 system-prompt arms (`neutral`, Wulff & Cummins `persona`, length-matched `placebo`), and 2 administration modes (`whole_form`, `item_alone`), `N = 40` replicates per cell (`17,280` planned calls; `32,400` IRW long item-response rows).

---

## Layout

```
models_prompt_arms.csv                    9 examinees across 5 model families
design.py                                 exact Wulff & Cummins persona/placebo bios + llmresp.forms v2
runner.py                                 resumable async runner (Anthropic, Gemini, Wiro) + IRW long export
analyse.py                                human-calibrated GRM EAP, W1/KS, attribute OLS R² + perm p,
                                          paired context reversals, Mantel r, λ1/λ2, Yen's Q3
brysbaert_dispersion.py                   PsychNorms 1,000-word dispersion bridge + human demographic ANOVA
build_report.py                           renders self-contained HTML/SVG report.html
wiro_codeword.py                          code word test: does Qwen on Wiro see the system message?
report.html                               full single-file interactive-free HTML/SVG write-up
external/                                 pinned Wulff & Cummins persona & placebo source tables
data/                                     IRW long responses, usage, refusals, and analysed JSON
out/                                      summary CSVs (GCBS + Brysbaert bridge + all 16 word_norms tables)
word_norms/src/                           Redivis fetch & split-half reliability pipeline for all 16 tables
tests/ & word_norms/tests/                17 automated verification tests (GRM parity, ICC, split-half, runner, decline rates)
raw/                                      gitignored raw JSONL responses & cached parquets
```

---

## Reproducing

Run from `oneoff/llm-respondents/`:

```sh
# 1. Re-export IRW long tables from raw/ (if raw/ is present)
python -m prompt_arms.runner --export-only

# 2. Re-run GCBS psychometric analysis (no API calls; reads data/ + baseline human calibration)
python -m prompt_arms.analyse

# 3. Re-run Brysbaert 2014 rater-dispersion bridge (downloads silicon-crowd + Redivis brysbaert)
python -m prompt_arms.brysbaert_dispersion

# 4. Rebuild self-contained report.html
python -m prompt_arms.build_report

# 5. Run all 17 verification tests
pytest -v prompt_arms/tests/test_prompt_arms.py prompt_arms/word_norms/tests/test_analyze_word_norms.py
```

---

## Reruns (approved on #1715, 2026-12-26)

`reruns.py` holds two runs: `deepseek_v41` whole form in the three arms with `max_tokens` 4096 instead of 1024 (120 requests), and q5, q10, q12, q14 asked alone (1,920) and inside the whole form (480) on `sonnet55`, `haiku55`, `glm54`, `qwen4_35b` with the option order printed or reversed. The order is drawn once per arm and replicate (seed 20261226, 20/20), shared by all models, items and both modes, so every whole-form/item-alone pair has one order. Reversed means reversed in the scale sentence of the instructions, the options line and the schema enum.

```sh
python -m prompt_arms.reruns        # dry run: requests, limits, cost ceiling; no key, no network
python -m prompt_arms.reruns --run  # PAID (ANTHROPIC_API_KEY, WIRO_API_KEY, WIRO_API_SECRET); resumable, 5 USD cap
python -m prompt_arms.reversals     # reversals by prompt and order, order effects, fixed answers, December next to new
pytest -q prompt_arms/tests/test_reruns.py
```

A reply without usage figures, a sent request without a reply and a gateway error (408, 500, 502, 504, 524) count against the cap at the ceiling of one try; a connection that never opened costs nothing. If every request of a wave fails (wrong key, empty account, no connection), the run stops there; start it again after the repair. A second run at the same time is refused, and Ctrl-C keeps the replies in flight. December's `printed` and `reversed` rows in `reversals` are the same replicates as the rerun's, all asked in the printed order. Records, request bodies and replies go to `raw/reruns/` (gitignored). Without that folder `reversals` prints the December reversals alone.

**Results (26 December 2026).** 2,520 requests, all answered, no failed request, $1.88. `deepseek_v41`: 120 of 120 whole forms answered, none cut off (`out/reruns_deepseek.csv`). Reversals: `out/reruns_reversals.csv` (by prompt and option order, December next to new) and `out/reruns_order_effects.csv`. Under `neutral`, `sonnet55` shifts q12 and q14 by +2.00 and +1.50 in the printed order and by 0.00 in the reversed one. Do not call either of these two a context effect without saying that it appears only in the printed option order. No other order effect survives a correction for 48 comparisons.

---

## Code word test: Qwen on Wiro (asked for on #1715, 2026-12-26)

`wiro_codeword.py` sends 40 requests and asks for a code word that stands in the system message or in the user message, with or without the answer format (`json_schema`), 10 per cell, with the same ten words in every cell.

| Code word in | Answer format | Found | Input tokens |
|---|---|---:|---|
| system message | on | 1 of 10 | 138 in the nine that lost it, 101 in the one that found it |
| system message | off | 10 of 10 | 101 to 103 |
| user message | on | 10 of 10 | 150 to 152 in nine, 104 in one |
| user message | off | 10 of 10 | 102 to 104 |

In all, 4,867 input and 396 output tokens, $0.00043; every reply ended with `stop` at the first try. With the format on, 18 of the 20 requests behave as if the usual route counts the format (about 48 more tokens for a word in the user message) and drops the system message. The other 2 counted the same as without the format and kept the word. A profile therefore belongs in the user message. The `neutral` system message is sent the same way, so it was probably lost at the higher count too. Nothing is rerun until Ben asks.

```sh
python -m prompt_arms.wiro_codeword        # dry run: one request per cell, sends nothing
python -m prompt_arms.wiro_codeword --run  # PAID (WIRO_API_KEY, WIRO_API_SECRET)
```

The table is in `out/wiro_codeword.csv`, requests and replies in `raw/reruns/wiro_codeword.jsonl` (gitignored).

---

## Run Log (2026-12-17 / 2026-12-18)

| Model (`label`) | Provider | Model ID | Requests | Succeeded | Errors | Cost (USD) |
|---|---|---|---:|---:|---:|---:|
| `haiku45` | anthropic | `claude-haiku-4-5` | 1,920 | 1,920 | 0 | $1.087 |
| `haiku55` | anthropic | `claude-haiku-5-5` | 1,920 | 1,920 | 0 | $0.228 |
| `sonnet55` | anthropic | `claude-sonnet-5-5` | 1,920 | 1,920 | 0 | $2.856 |
| `opus55` | anthropic | `claude-opus-5-5` | 1,920 | 1,920 | 0 | $9.138 |
| `gemini4_hydro` | gemini | `gemini-4-hydrogen` | 1,920 | 1,920 | 0 | $4.960 |
| `gemini4_carbon` | gemini | `gemini-4-carbon` | 1,920 | 1,920 | 0 | $5.000 |
| `qwen4_35b` | wiro | `alibaba/qwen-4-35b-a3b` | 1,920 | 1,920 | 0 | $0.023 |
| `deepseek_v41` | wiro | `deepseek/v4-1-flash` | 1,931 | 1,917 | 14 | $0.306 |
| `glm54` | wiro | `glm/5-4` | 1,920 | 1,920 | 0 | $0.788 |
| **Total** | **3 APIs / 5 families** | **9 models** | **17,291** | **17,277** | **14** | **$24.386** |

**`qwen4_35b` and the system prompt (found on 26 December 2026).** Every persona and placebo request contains the bio. But in 1,146 of 1,280 of them (360 of 400 in the reruns) Wiro counted exactly the input tokens of the neutral prompt, and the answers hardly differ from neutral, so the model probably never saw the bio. Its `persona` and `placebo` cells are not usable. This never happens with the other eight models. `reversals` prints the check for the reruns, and the code word test below shows where the system message goes.

**The 14 `deepseek_v41` errors.** All are whole-form requests in which no try returned an answer. Eleven runs failed in the first pass and were sent again; eight then succeeded, and three (`neutral` r13, `persona` r11 and r36) failed a second time, which leaves 45 item rows empty. These were not malformed JSON: the billed cost of each failure equals three tries of exactly 1,024 output tokens (the `max_tokens` set for this model) plus the input charge, so the replies were cut off at the token limit. The log keeps no stop reason for failed tries, so this is inferred from the cost. The same limit cut off at least one try in 36 other whole-form runs, which succeeded on an automatic repeat. In all, 47 of the 120 whole-form runs were affected (`neutral` 16, `persona` 23, `placebo` 8), so these cells favour short replies and should be rerun with a higher limit.

All 9 models × 3 arms × 2 modes = 54 cells are exported in IRW long format (`data/psychotools_conspiracist__prompt_arms_llm.csv`, 32,400 rows; `data/psychotools_conspiracist__prompt_arms_refusals.csv`, 539 rows). None of the baseline files in `oneoff/llm-respondents/` were modified.
