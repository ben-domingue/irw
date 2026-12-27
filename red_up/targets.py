"""The Redivis destinations red_up can upload to, and how it guesses one.

There is deliberately no dataset list in this file. `metadata/redivis_config.R`
is already authoritative for the owner and the dataset names (ARCHITECTURE.md
section 5), and the project already carries three files that each call
themselves the single source of truth -- they have drifted once (#1733). So
this module *parses* the R file rather than restating it, and raises rather
than guessing if it cannot.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

#: Filenames matching this go to the item-text dataset, never to a shard.
ITEMS_SUFFIX = "__items.csv"

#: How each dataset outside core is labelled in the menu: the four other data
#: families, plus metadata and item text. Keys are the `source`
#: names `redivis_config.R` uses. Note "pairs" is `irw_competitions`: there is
#: no `irw_pairs` dataset and never has been.
#:
#: "text", "conj" and "rank" are the odd ones out: item text, conjoint and
#: rankings are *shard lists* (`IRW_TEXT_DATASETS`, `IRW_CONJ_DATASETS`,
#: `IRW_RANK_DATASETS`), not entries in `IRW_AUX_DATASETS`, for the same reason
#: the core warehouses are a list -- Redivis caps a dataset at 1000 tables.
#: Their labels still live here so the menu reads uniformly.
AUX_LABELS = {
    "text": "item text (__items.csv)",
    "meta": "metadata tables",
    "nom": "nominal",
    "comp": "pairs / competitions",
    "sim": "simulated + synthetic",
    "conj": "conjoint experiments",
    "rank": "rankings",
    "cov": "covariance matrices",
}


class ConfigError(RuntimeError):
    """redivis_config.R could not be located or parsed."""


@dataclass(frozen=True)
class Target:
    """One Redivis dataset the uploader can write to."""

    name: str          # the Redivis dataset name, e.g. "item_response_warehouse_6"
    label: str         # what the menu shows
    kind: str          # "core" | "aux"
    source: str | None = None   # the aux `source` key ("text", "meta", ...), else None

    @property
    def is_itemtext(self) -> bool:
        return self.source == "text"

    @property
    def is_meta(self) -> bool:
        return self.source == "meta"

    @property
    def is_conj(self) -> bool:
        return self.source == "conj"

    @property
    def is_rank(self) -> bool:
        return self.source == "rank"

    @property
    def is_cov(self) -> bool:
        return self.source == "cov"


#: The aux sources declared as their own shard-list vector in redivis_config.R
#: rather than as a key of IRW_AUX_DATASETS: source -> R symbol.
SHARD_VECTORS = {"text": "IRW_TEXT_DATASETS", "conj": "IRW_CONJ_DATASETS",
                 "rank": "IRW_RANK_DATASETS"}


def find_config(start: Path | None = None) -> Path:
    """Locate metadata/redivis_config.R by walking up from this file.

    Walking up from `__file__` (not from the cwd) is deliberate: red_up is
    meant to run from any directory, so the config must be found relative to
    the installed package, which lives inside the `src` checkout.
    """
    here = (start or Path(__file__)).resolve()
    for parent in here.parents:
        candidate = parent / "metadata" / "redivis_config.R"
        if candidate.is_file():
            return candidate
    raise ConfigError(
        "Could not find metadata/redivis_config.R above "
        f"{here}. red_up must be installed from the `src` checkout so it can "
        "read the authoritative dataset list."
    )


def _parse_char_vector(text: str, symbol: str) -> list[tuple[str | None, str]]:
    """Pull `SYMBOL <- c("a", "b")` or `c(k = "a", ...)` out of R source.

    Returns (name_or_None, value) pairs in file order. Comments are stripped
    first so a commented-out dataset name is not picked up as a live one.
    """
    match = re.search(rf"^{re.escape(symbol)}\s*<-\s*c\((.*?)\)", text, re.S | re.M)
    if not match:
        raise ConfigError(f"{symbol} not found in redivis_config.R")
    body = re.sub(r"#[^\n]*", "", match.group(1))
    pairs = re.findall(r"(?:(\w+)\s*=\s*)?[\"']([^\"']+)[\"']", body)
    out = [(key or None, value) for key, value in pairs]
    if not out:
        raise ConfigError(f"{symbol} in redivis_config.R parsed to nothing")
    return out


def load_registry(config_path: Path | None = None) -> tuple[str, list[Target]]:
    """Return (owner, targets) read from redivis_config.R.

    Core shards come first, oldest to newest, then the aux datasets in the
    order AUX_LABELS declares (so the menu reads text/meta/nominal/pairs/sim
    rather than whatever order the R file happens to use).
    """
    path = config_path or find_config()
    text = path.read_text()

    owner_match = re.search(r"^IRW_OWNER\s*<-\s*[\"']([^\"']+)[\"']", text, re.M)
    if not owner_match:
        raise ConfigError(f"IRW_OWNER not found in {path}")
    owner = owner_match.group(1)

    targets = [
        Target(name=value, label="response data", kind="core")
        for _, value in _parse_char_vector(text, "IRW_CORE_DATASETS")
    ]
    if not targets:
        raise ConfigError("IRW_CORE_DATASETS is empty")
    targets[-1] = Target(
        name=targets[-1].name, label="response data (newest shard)", kind="core"
    )

    # Item-text shards, appended before the other aux datasets so the menu
    # still reads text / meta / nominal / pairs / sim.
    text_shards = [
        Target(name=value, label=AUX_LABELS["text"], kind="aux", source="text")
        for _, value in _parse_char_vector(text, "IRW_TEXT_DATASETS")
    ]
    if not text_shards:
        raise ConfigError("IRW_TEXT_DATASETS is empty")
    if len(text_shards) > 1:
        text_shards[-1] = Target(
            name=text_shards[-1].name,
            label=f"{AUX_LABELS['text']} -- newest shard",
            kind="aux", source="text",
        )
    targets.extend(text_shards)

    aux = dict(
        (key, value)
        for key, value in _parse_char_vector(text, "IRW_AUX_DATASETS")
        if key
    )
    if "text" in aux:
        # Declared in two places, which is how the three "single source of
        # truth" files drifted before (#1733). Refuse rather than pick one.
        raise ConfigError(
            "redivis_config.R declares item text twice: `text` is a key in "
            "IRW_AUX_DATASETS and IRW_TEXT_DATASETS also exists. Item text is a "
            "shard list -- remove the `text =` entry from IRW_AUX_DATASETS."
        )
    unknown = set(aux) - set(AUX_LABELS)
    if unknown:
        raise ConfigError(
            f"redivis_config.R has aux source(s) red_up does not know: "
            f"{sorted(unknown)}. Add them to AUX_LABELS in targets.py."
        )

    # The other shard-list sources: conjoint (IRW_CONJ_DATASETS, since
    # irw_conjoint neared the cap) and rankings (IRW_RANK_DATASETS, a shard
    # list from its registration). Each vector is optional in the file so an
    # older config, with `conj =` still inside IRW_AUX_DATASETS, keeps parsing;
    # declaring a source both ways is refused.
    shard_lists: dict[str, list[Target]] = {}
    for source, symbol in SHARD_VECTORS.items():
        if source == "text" or not re.search(rf"^{symbol}\s*<-", text, re.M):
            continue
        if source in aux:
            raise ConfigError(
                f"redivis_config.R declares {AUX_LABELS[source]} twice: `{source}` is a "
                f"key in IRW_AUX_DATASETS and {symbol} also exists. It is a shard "
                f"list -- remove the `{source} =` entry from IRW_AUX_DATASETS."
            )
        shards = [
            Target(name=value, label=AUX_LABELS[source], kind="aux", source=source)
            for _, value in _parse_char_vector(text, symbol)
        ]
        if len(shards) > 1:
            shards[-1] = Target(
                name=shards[-1].name,
                label=f"{AUX_LABELS[source]} -- newest shard",
                kind="aux", source=source,
            )
        shard_lists[source] = shards

    for source, label in AUX_LABELS.items():
        if source in shard_lists:
            targets.extend(shard_lists[source])
        elif source != "text" and source in aux:
            targets.append(
                Target(name=aux[source], label=label, kind="aux", source=source)
            )
    return owner, targets


def newest_shard(targets: list[Target]) -> Target:
    """The shard new response data goes to by default."""
    core = [t for t in targets if t.kind == "core"]
    if not core:
        raise ConfigError("no core shards in the registry")
    return core[-1]


#: Where new response data goes by default, overriding "newest shard" while it
#: is set -- the core-shard twin of ITEMTEXT_DEFAULT below, and safe for the
#: same reason: it changes only where tables that exist nowhere yet are created.
#: 2026-10-07: Ben switched new response data to shard 5
#: (item_response_warehouse_6 near the 1000-table cap; shard 5 at ~290).
#: 2026-10-15: unpinned. Shards 5 and 6 are both near the cap (962 and 926
#: released), so new tables go to the newest shard. Still unpinned on
#: 2026-10-21, when that newest shard became item_response_warehouse_8:
#: registering a shard is all it takes to redirect new tables to it.
#: 2026-11-09: still unpinned; item_response_warehouse_9 registered with shard 8
#: at 864 released tables, so new tables now go to shard 9.
#: 2026-11-23: still unpinned; item_response_warehouse_10 (0q2k) registered with
#: shard 9 at 990 in its draft, so new tables now go to shard 10.
#: 2026-11-27: item_response_warehouse_11 (dts6) registered and released (v1.0)
#: so clients and the site can see it; pinned to shard 10 at Ben's request
#: (897 tables in its draft) until he says to start filling 11.
#: 2026-11-27: shard 10 published at the 1000-table cap; unpinned at Ben's
#: request, so new tables go to the newest shard, item_response_warehouse_11.
#: 2026-12-09: item_response_warehouse_12 (ac1e) registered and released (v1.0)
#: so clients and the site can see it; pinned to shard 11 (572 tables) as was
#: done for shard 11, until Ben says to start filling 12.
#: 2026-12-14: shard 11 is at the 1000-table cap; unpinned at Ben's request, so
#: new tables go to the newest shard, item_response_warehouse_12.
#: 2026-12-19: item_response_warehouse_13 (f79t) released (v1.0, 52 tables)
#: with shard 12 at 966; left unpinned, so new tables go to shard 13.
#: 2026-12-26: item_response_warehouse_14 (5zgg) registered with shard 13 at 990
#: tables; still unpinned, so new tables go to shard 14.
#: 2026-12-26: item_response_warehouse_15 (72gb) registered with shard 14 at 919
#: tables in its draft; pinned to shard 14 until that is full. Then set this back
#: to None, or pass --dataset item_response_warehouse_15.
CORE_DEFAULT: str | None = "item_response_warehouse_14"


def core_target(targets: list[Target]) -> Target:
    """The response-data destination: the pinned shard, else the newest."""
    if CORE_DEFAULT is not None:
        for shard in targets:
            if shard.kind == "core" and shard.name == CORE_DEFAULT:
                return shard
    return newest_shard(targets)


def text_shards(targets: list[Target]) -> list[Target]:
    """Every item-text shard, oldest to newest."""
    return [t for t in targets if t.is_itemtext]


def newest_text_shard(targets: list[Target]) -> Target | None:
    """The shard new item text goes to by default."""
    shards = text_shards(targets)
    return shards[-1] if shards else None


#: Where new item text goes by default, overriding "newest shard" while it is
#: set. Pinned 2026-09-24 because `irw_text_2` held 987 of Redivis' 1000-table
#: cap and `irw_text` 694. `irw_text_3` was registered the same day (seed table
#: only), and Ben ruled to keep filling `irw_text` first: set this to None when
#: `irw_text` reaches ~990 tables, and new item text goes to `irw_text_3`.
#:
#: This does not reintroduce shadowing. A *new* table has no copy anywhere for
#: an older shard to be hidden behind, and a table that already lives in a newer
#: shard is caught by `planning.build` as ELSEWHERE and, by default, updated
#: where it lives (`_home_for` in cli.py). The pin changes only where tables
#: that exist nowhere yet are created. Do not reorder IRW_TEXT_DATASETS
#: instead: clients read that order to resolve newest-first.
#: 2026-09-25: Ben switched new item text to irw_text_3 (irw_text at 965 of ~990).
#: 2026-10-30: irw_text_4 registered (irw_text_3 at 954); new item text goes there.
ITEMTEXT_DEFAULT: str | None = None


def itemtext_target(targets: list[Target]) -> Target | None:
    """The item-text destination: the pinned shard, else the newest.

    Uploading an *existing* table into an older text shard would be the
    shadowing bug in reverse -- clients resolve newest-first, so a table written
    to shard 1 while shard 2 holds a copy stays invisible. That case never
    reaches here as a create: see ITEMTEXT_DEFAULT.
    """
    if ITEMTEXT_DEFAULT is not None:
        for shard in text_shards(targets):
            if shard.name == ITEMTEXT_DEFAULT:
                return shard
    return newest_text_shard(targets)


#: Columns a table must have to belong in a given destination.
#:
def conj_shards(targets: list[Target]) -> list[Target]:
    """Every conjoint shard, oldest to newest."""
    return [t for t in targets if t.is_conj]


#: Where NEW conjoint tables go. The conj twin of ITEMTEXT_DEFAULT: while set,
#: a table that exists nowhere yet is created here rather than in the newest
#: shard; a table that already lives in some conj shard is still updated there
#: (planning.build marks it UPDATE or ELSEWHERE, and `_home_for` sends it
#: home). None means "the newest shard in IRW_CONJ_DATASETS". Ben, 2026-10-09:
#: new conjoint tables go to the new shard (irw_conjoint_2) rather than filling
#: irw_conjoint to the cap; irw_conjoint keeps its 806 tables and the room left
#: there serves in-place repairs. cli's table-cap check stops any upload that
#: would take a dataset past Redivis' 1000 tables.
CONJ_DEFAULT: str | None = None


def conj_target(targets: list[Target]) -> Target | None:
    """The conjoint destination: the pinned shard, else the newest."""
    shards = conj_shards(targets)
    if CONJ_DEFAULT is not None:
        for shard in shards:
            if shard.name == CONJ_DEFAULT:
                return shard
    return shards[-1] if shards else None


def rank_shards(targets: list[Target]) -> list[Target]:
    """Every rankings shard, oldest to newest."""
    return [t for t in targets if t.is_rank]


#: Where NEW rankings tables go: the rank twin of CONJ_DEFAULT, with the same
#: meaning (None: the newest shard in IRW_RANK_DATASETS; a table that already
#: lives in some rank shard is still updated there). One shard, irw_rank, at
#: registration (2026-10-15). 2026-11-01: irw_rank_2 registered, because the
#: FairVote backlog (501 tables onto 514 live) passes the cap; irw_rank is
#: filled to ~950 by naming it with `--dataset irw_rank`, and with this None
#: every new table that does not name a shard goes to irw_rank_2. The cli's
#: table-cap check refuses an upload that would take irw_rank past 1000.
RANK_DEFAULT: str | None = None


def rank_target(targets: list[Target]) -> Target | None:
    """The rankings destination: the pinned shard, else the newest."""
    shards = rank_shards(targets)
    if RANK_DEFAULT is not None:
        for shard in shards:
            if shard.name == RANK_DEFAULT:
                return shard
    return shards[-1] if shards else None


#: Response data (the shards, plus nominal and simsyn) is `datastandard.md`'s
#: schema. Item text is the shape `itemtext/join.R` writes. Two destinations
#: are deliberately unchecked: `irw_competitions` holds pairwise/arena data
#: whose columns vary by sport and source, and `irw_meta` holds a fixed list
#: of metadata tables (cli.META_TABLES), each with its own schema -- membership
#: in that list is the gate there, not a column set.
REQUIRED_COLUMNS: dict[str, tuple[str, ...]] = {
    "response": ("id", "item", "resp"),
    "text": ("table", "item", "item_text"),
    "comp": (),
    "meta": (),
    #: Conjoint tables have no item/resp: one row per respondent x task x
    #: profile (data/conjoint/README.md). checks.validate_for_target runs
    #: irw_validate.conjoint for this source instead of the core validator.
    "conj": ("id", "task", "profile"),
    #: Rankings tables keep the core column names, but resp is a position and
    #: a repeated id x item is allowed (data/rankings/README.md), so
    #: checks.validate_for_target runs irw_validate.rankings for this source.
    #: The column check alone cannot tell a rankings table from a core one;
    #: the destination does.
    "rank": ("id", "task", "item", "resp"),
    #: Covariance tables hold one published matrix, not responses: a row per
    #: cell of the lower triangle plus optional sd/mean rows
    #: (data/covariance/README.md). checks.validate_for_target runs
    #: irw_validate.cov for this source, gated on data/covariance/matrices.csv.
    "cov": ("stat", "var1", "var2", "value", "n"),
}


def required_columns(target: Target) -> tuple[str, ...]:
    return REQUIRED_COLUMNS.get(target.source or "response",
                                REQUIRED_COLUMNS["response"])


def eligible(path: Path, target: Target) -> str | None:
    """Why `path` must not go to `target`, or None if it may.

    This is the guard against the failure that `itemtext/itemtables/clean/`
    exists to clean up after: the old uploaders walked a directory and turned
    *every* .csv into a Redivis table, so a `notes.csv` or `provenance.csv`
    sitting beside the real output became a table. Those files legitimately
    live in item-text batch directories, so they are excluded rather than
    treated as an error -- but they are always named on screen, never dropped
    quietly.
    """
    is_items = path.name.endswith(ITEMS_SUFFIX)
    if target.is_itemtext and not is_items:
        return f"not {ITEMS_SUFFIX} -- {target.name} holds item text only"
    if not target.is_itemtext and is_items:
        return f"{ITEMS_SUFFIX} is item text, not response data"
    return None


def guess_target(files: list[Path], targets: list[Target]) -> Target:
    """Pick the default destination from the filenames.

    *Any* `*__items.csv` present means this is an item-text directory --
    response-data batches never contain one, whereas item-text batches
    routinely carry a `provenance.csv`, `notes.csv` and `audit_report.csv`
    alongside the real output. Guessing by majority would send those three to
    a warehouse shard. Everything that does not fit the chosen target is
    excluded by `eligible` and listed.
    """
    if any(f.name.endswith(ITEMS_SUFFIX) for f in files):
        target = itemtext_target(targets)
        if target is None:
            raise ConfigError("no item-text dataset in redivis_config.R")
        return target
    return core_target(targets)
