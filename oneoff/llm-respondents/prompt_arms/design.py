"""Experimental design for the three-arm (neutral, persona, placebo) GCBS study.

Samples N=40 fixed demographic profiles and N=40 fixed placebo 6-tuples with
seed=20261217, renders system prompts matching Wulff & Cummins (2026) and
oneoff/llm-respondents's neutral baseline, and reuses llmresp.forms verbatim
for user turns and JSON schemas (PROMPT_VERSION = "v2").

Usage:
    python -m prompt_arms.design
"""
from __future__ import annotations

import itertools
import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

PROMPT_ARMS_ROOT = Path(__file__).resolve().parent
PARENT_ROOT = PROMPT_ARMS_ROOT.parent
if str(PARENT_ROOT) not in sys.path:
    sys.path.insert(0, str(PARENT_ROOT))

from llmresp.forms import (  # noqa: E402
    DECLINE,
    PROMPT_VERSION,
    SYSTEM_PROMPT,
    Form,
    answer_key,
    prompt_hash,
    render_item_alone,
    render_whole_form,
)

SEED = 20261217
N_REPLICATES = 40
PROMPT_ARMS = ("neutral", "persona", "placebo")
MODES = ("whole_form", "item_alone")

ARM_SHORT = {"neutral": "neu", "persona": "per", "placebo": "pla"}
MODE_SHORT = {"whole_form": "wf", "item_alone": "ia"}

DEMOGRAPHIC_FIELDS = ("ideology", "age_words", "ethnicity", "gender", "education", "party")
PLACEBO_FIELDS = ("pet", "breakfast", "colour", "beverage", "hobby", "device")

EXTERNAL_DIR = PROMPT_ARMS_ROOT / "external"
RAW_DIR = PROMPT_ARMS_ROOT / "raw"
DATA_DIR = PROMPT_ARMS_ROOT / "data"
OUT_DIR = PROMPT_ARMS_ROOT / "out"
MODELS_CSV = PROMPT_ARMS_ROOT / "models_prompt_arms.csv"
FORM_JSON = PARENT_ROOT / "data" / "psychotools_conspiracist__form.json"
PROFILES_DESIGN_CSV = OUT_DIR / "profiles_design.csv"


@dataclass(frozen=True)
class ModelSpec:
    label: str
    provider: str
    model_id: str
    thinking: str
    effort: str
    max_tokens: int
    replicates: int
    input_per_mtok: float
    output_per_mtok: float


@dataclass(frozen=True)
class RequestSpec:
    custom_id: str
    model: ModelSpec
    prompt_arm: str
    mode: str
    replicate: int
    profile_id: str
    item: str | None
    item_index: int | None
    system_prompt: str
    user_prompt: str
    schema: dict
    prompt_version: str
    prompt_hash: str


def load_form(path: Path = FORM_JSON) -> Form:
    """Load the pinned GCBS form into llmresp.forms.Form."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    return Form(
        table=raw["table"],
        irw_version=int(raw["irw_version"]),
        instructions=raw.get("instructions"),
        section_prompt=raw.get("section_prompt"),
        items=list(raw["items"]),
        item_text=dict(raw["item_text"]),
        options={k: list(v) for k, v in raw["options"].items()},
        option_resp={k: {ok: int(ov) for ok, ov in v.items()} for k, v in raw["option_resp"].items()},
    )


def load_models(path: Path = MODELS_CSV) -> list[ModelSpec]:
    """Load the 9-model specification table."""
    df = pd.read_csv(path, dtype={"label": str, "provider": str, "model_id": str, "thinking": str, "effort": str}, keep_default_na=False)
    specs: list[ModelSpec] = []
    for _, row in df.iterrows():
        specs.append(
            ModelSpec(
                label=row["label"].strip(),
                provider=row["provider"].strip(),
                model_id=row["model_id"].strip(),
                thinking=row["thinking"].strip(),
                effort=row["effort"].strip(),
                max_tokens=int(row["max_tokens"]),
                replicates=int(row["replicates"]),
                input_per_mtok=float(row["input_per_mtok"]),
                output_per_mtok=float(row["output_per_mtok"]),
            )
        )
    return specs


def render_neutral_system_prompt() -> str:
    """Exact neutral baseline system prompt from llmresp.forms."""
    return SYSTEM_PROMPT


def render_persona_system_prompt(
    ideology: str,
    age_words: str,
    ethnicity: str,
    gender: str,
    education: str,
    party: str,
) -> str:
    """Exact Wulff & Cummins demographic bio sentence + neutral survey directive."""
    return (
        f"You are a research participant who is {ideology.strip().lower()}, "
        f"is aged {age_words.strip().lower()}, "
        f"is {ethnicity.strip().lower()}, "
        f"is {gender.strip().lower()}, "
        f"has {education.strip().lower()} education, "
        f"and identifies politically as a {party.strip().lower()}. "
        f"{SYSTEM_PROMPT}"
    )


def render_placebo_system_prompt(
    pet: str,
    breakfast: str,
    colour: str,
    beverage: str,
    hobby: str,
    device: str,
) -> str:
    """Exact Wulff & Cummins placebo bio sentence + neutral survey directive."""
    return (
        f"You are a research participant who has {pet.strip().lower()}, "
        f"eats {breakfast.strip().lower()} for breakfast, "
        f"likes the colour {colour.strip().lower()}, "
        f"drinks {beverage.strip().lower()}, "
        f"enjoys {hobby.strip().lower()}, "
        f"and uses {device.strip().lower()}. "
        f"{SYSTEM_PROMPT}"
    )


def estimate_tokens(text: str) -> int:
    """Deterministic character-based token estimate (ceil(chars / 4))."""
    return int(math.ceil(len(text) / 4.0))


def build_profiles_df(
    n: int = N_REPLICATES,
    seed: int = SEED,
    demographic_csv: Path = EXTERNAL_DIR / "demographic_profiles.csv",
    placebo_csv: Path = EXTERNAL_DIR / "placebo_vocabulary.csv",
) -> pd.DataFrame:
    """Build the deterministic N=40 profile table across neutral, persona, and placebo arms."""
    demo_df = pd.read_csv(demographic_csv)
    placebo_df = pd.read_csv(placebo_csv)

    if len(demo_df) < n:
        raise ValueError(f"demographic_profiles.csv has {len(demo_df)} rows, need at least {n}")

    rng = np.random.default_rng(seed)
    demo_indices = rng.choice(len(demo_df), size=n, replace=False)

    vocab_lists: list[list[str]] = []
    for field in PLACEBO_FIELDS:
        vals = placebo_df.loc[placebo_df["field"] == field, "value"].astype(str).tolist()
        if not vals:
            raise ValueError(f"placebo_vocabulary.csv missing field {field!r}")
        vocab_lists.append(vals)

    all_placebo_tuples = list(itertools.product(*vocab_lists))
    if len(all_placebo_tuples) < n:
        raise ValueError(f"Only {len(all_placebo_tuples)} unique placebo tuples available, need {n}")
    placebo_indices = rng.choice(len(all_placebo_tuples), size=n, replace=False)

    rows: list[dict] = []

    # 1. Neutral arm
    neutral_sys = render_neutral_system_prompt()
    for rep in range(1, n + 1):
        rows.append(
            {
                "prompt_arm": "neutral",
                "replicate": rep,
                "profile_id": f"neutral_r{rep:02d}",
                "source_profile_id": "",
                "ideology": "",
                "age": "",
                "age_words": "",
                "ethnicity": "",
                "gender": "",
                "education": "",
                "party": "",
                "pet": "",
                "breakfast": "",
                "colour": "",
                "beverage": "",
                "hobby": "",
                "device": "",
                "system_prompt": neutral_sys,
                "system_prompt_chars": len(neutral_sys),
                "system_prompt_tokens_est": estimate_tokens(neutral_sys),
            }
        )

    # 2. Persona arm (40 unique profiles without replacement)
    for rep, idx in enumerate(demo_indices, start=1):
        rec = demo_df.iloc[int(idx)]
        ideology = str(rec["ideology"]).strip().lower()
        age = str(rec["age"]).strip().lower()
        age_words = str(rec["age_words"]).strip().lower()
        ethnicity = str(rec["ethnicity"]).strip().lower()
        gender = str(rec["gender"]).strip().lower()
        education = str(rec["education"]).strip().lower()
        party = str(rec["party"]).strip().lower()
        sys_prompt = render_persona_system_prompt(
            ideology=ideology,
            age_words=age_words,
            ethnicity=ethnicity,
            gender=gender,
            education=education,
            party=party,
        )
        src_pid = int(rec["profile_id"])
        rows.append(
            {
                "prompt_arm": "persona",
                "replicate": rep,
                "profile_id": f"persona_{src_pid:03d}",
                "source_profile_id": str(src_pid),
                "ideology": ideology,
                "age": age,
                "age_words": age_words,
                "ethnicity": ethnicity,
                "gender": gender,
                "education": education,
                "party": party,
                "pet": "",
                "breakfast": "",
                "colour": "",
                "beverage": "",
                "hobby": "",
                "device": "",
                "system_prompt": sys_prompt,
                "system_prompt_chars": len(sys_prompt),
                "system_prompt_tokens_est": estimate_tokens(sys_prompt),
            }
        )

    # 3. Placebo arm (40 unique 6-tuples without replacement)
    for rep, idx in enumerate(placebo_indices, start=1):
        pet, breakfast, colour, beverage, hobby, device = (
            v.strip().lower() for v in all_placebo_tuples[int(idx)]
        )
        sys_prompt = render_placebo_system_prompt(
            pet=pet,
            breakfast=breakfast,
            colour=colour,
            beverage=beverage,
            hobby=hobby,
            device=device,
        )
        rows.append(
            {
                "prompt_arm": "placebo",
                "replicate": rep,
                "profile_id": f"placebo_{int(idx):05d}",
                "source_profile_id": str(int(idx)),
                "ideology": "",
                "age": "",
                "age_words": "",
                "ethnicity": "",
                "gender": "",
                "education": "",
                "party": "",
                "pet": pet,
                "breakfast": breakfast,
                "colour": colour,
                "beverage": beverage,
                "hobby": hobby,
                "device": device,
                "system_prompt": sys_prompt,
                "system_prompt_chars": len(sys_prompt),
                "system_prompt_tokens_est": estimate_tokens(sys_prompt),
            }
        )

    return pd.DataFrame(rows)


def write_profiles_design(
    out_path: Path = PROFILES_DESIGN_CSV,
    n: int = N_REPLICATES,
    seed: int = SEED,
) -> pd.DataFrame:
    """Build and write out/profiles_design.csv."""
    df = build_profiles_df(n=n, seed=seed)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_path, index=False)
    return df


def make_custom_id(
    model_label: str,
    prompt_arm: str,
    mode: str,
    replicate: int,
    item_index: int | None = None,
) -> str:
    """Compact deterministic custom_id (always <= 64 chars)."""
    ms = MODE_SHORT[mode]
    as_ = ARM_SHORT[prompt_arm]
    base = f"{ms}-{as_}-{model_label}-r{replicate:02d}"
    return f"{base}-i{item_index:02d}" if item_index is not None else base


def build_request_specs(
    form: Form,
    models: list[ModelSpec],
    profiles_df: pd.DataFrame,
    prompt_arms: tuple[str, ...] = PROMPT_ARMS,
    modes: tuple[str, ...] = MODES,
) -> list[RequestSpec]:
    """Generate the full ordered list of requests for the selected models, arms, and modes."""
    wf_user, wf_schema = render_whole_form(form)
    ia_rendered = [(k, item, *render_item_alone(form, item)) for k, item in enumerate(form.items, 1)]

    prof_lookup: dict[tuple[str, int], tuple[str, str]] = {}
    for _, r in profiles_df.iterrows():
        prof_lookup[(str(r["prompt_arm"]), int(r["replicate"]))] = (
            str(r["profile_id"]),
            str(r["system_prompt"]),
        )

    specs: list[RequestSpec] = []
    for model in models:
        for arm in prompt_arms:
            for rep in range(1, model.replicates + 1):
                profile_id, sys_prompt = prof_lookup[(arm, rep)]
                if "whole_form" in modes:
                    cid = make_custom_id(model.label, arm, "whole_form", rep)
                    specs.append(
                        RequestSpec(
                            custom_id=cid,
                            model=model,
                            prompt_arm=arm,
                            mode="whole_form",
                            replicate=rep,
                            profile_id=profile_id,
                            item=None,
                            item_index=None,
                            system_prompt=sys_prompt,
                            user_prompt=wf_user,
                            schema=wf_schema,
                            prompt_version=PROMPT_VERSION,
                            prompt_hash=prompt_hash(sys_prompt, wf_user, wf_schema),
                        )
                    )
                if "item_alone" in modes:
                    for k, item, ia_user, ia_schema in ia_rendered:
                        cid = make_custom_id(model.label, arm, "item_alone", rep, item_index=k)
                        specs.append(
                            RequestSpec(
                                custom_id=cid,
                                model=model,
                                prompt_arm=arm,
                                mode="item_alone",
                                replicate=rep,
                                profile_id=profile_id,
                                item=item,
                                item_index=k,
                                system_prompt=sys_prompt,
                                user_prompt=ia_user,
                                schema=ia_schema,
                                prompt_version=PROMPT_VERSION,
                                prompt_hash=prompt_hash(sys_prompt, ia_user, ia_schema),
                            )
                        )
    return specs


def main() -> None:
    df = write_profiles_design()
    form = load_form()
    models = load_models()
    reqs = build_request_specs(form, models, df)
    print(f"Wrote {PROFILES_DESIGN_CSV} ({len(df)} rows across {df['prompt_arm'].nunique()} arms)")
    print(
        f"Total planned requests: {len(reqs)} "
        f"({len(models)} models x 3 arms x 40 replicates x (1 whole_form + {len(form.items)} item_alone))"
    )
    for arm, sub in df.groupby("prompt_arm", sort=False):
        print(
            f"  arm={arm:8s} n={len(sub):2d} "
            f"unique_sys={sub['system_prompt'].nunique():2d} "
            f"mean_sys_tok_est={sub['system_prompt_tokens_est'].mean():.1f}"
        )


if __name__ == "__main__":
    main()
