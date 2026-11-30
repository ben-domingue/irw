"""The seen-set: every deposit or paper the tracked ledgers already hold, as one set of keys.

A scouting run asks "have we seen this one?" of three committed files:

  data/rankings/candidates.csv   column `doi` (a DOI, or the page URL when a source has none)
  data/conjoint/candidates.csv   column `doi`
  metadata/conj_biblio.csv       columns `DOI__for_paper_`, `DOI__for_data_`, `URL__for_data_`

`URL__for_data_` is read as well as the two DOI columns because an OSF deposit
often shows up only as a data URL (irw#3742).

    import sys; sys.path.insert(0, "<repo>/automated_finding")
    import seen_set

    seen = seen_set.seen_set("<repo>")            # or seen_set.seen_set(rankings=..., conjoint=..., biblio=...)
    seen_set.is_seen(seen, "10.17605/OSF.IO/AB3CD")   # same key as osf.io/ab3cd and a bare AB3CD

One key per identifier, so every spelling of it meets in the set:

  * DOI: lowercase, without `https://doi.org/`, `http://dx.doi.org/` or `doi:`,
    without whitespace or trailing punctuation, and with the repository version suffix
    collapsed the way `reserved.canonical_doi` does (figshare `.v2`, Mendeley `.1`, Dryad `.1`).
  * OSF: `10.17605/osf.io/<node>`, `osf.io/<node>` (any scheme, `www.`, subpath or query)
    and a bare five-character node id all become `osf:<node>`, lowercase. Other OSF DOIs
    (`10.31219/osf.io/...` preprints) are ordinary DOIs.
  * Any other URL: `url:` plus the address without scheme, `www.`, fragment or trailing slash.
  * Anything else that is not empty is kept, lowercased (for example a `hdl:` handle).
  * Empty cells and `NA` are ignored.

A ledger that lacks one of the columns above raises: a renamed column would otherwise
read as a ledger with nothing in it.

    python seen_set.py [REPO_ROOT]      rows read and keys per ledger
"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
from reserved import canonical_doi  # noqa: E402

#: path under the repo root -> the columns that identify a deposit or a paper.
LEDGERS = {
    "rankings": ("data/rankings/candidates.csv", ("doi",)),
    "conjoint": ("data/conjoint/candidates.csv", ("doi",)),
    "biblio": ("metadata/conj_biblio.csv", ("DOI__for_paper_", "DOI__for_data_", "URL__for_data_")),
}

_EMPTY = {"", "na", "n/a", "nan", "none", "null"}
_DOI_PREFIX = re.compile(r"^(?:doi:\s*|(?:https?://)?(?:www\.|dx\.)?doi\.org/)", re.I)
_DOI = re.compile(r"^10\.\d{4,9}/\S+$")
_OSF_DOI = re.compile(r"^10\.17605/osf\.io/([a-z0-9]{5})(?![a-z0-9])")
_OSF_URL = re.compile(r"^(?:https?://)?(?:www\.)?osf\.io/([a-z0-9]{5})(?![a-z0-9])", re.I)
_OSF_NODE = re.compile(r"^[a-z0-9]{5}$", re.I)


def _strip_trailing(s: str) -> str:
    """Trailing punctuation a cell picked up from prose. A `)` stays when it closes a `(`."""
    while s:
        if s[-1] in ".,;:'\"" or (s[-1] == ")" and s.count(")") > s.count("(")):
            s = s[:-1]
        else:
            return s
    return s


def normalise(value) -> str | None:
    """The key of one cell or one candidate identifier; None when it is empty or NA."""
    s = _strip_trailing("" if value is None else str(value).strip())
    if s.lower() in _EMPTY:
        return None
    s = _DOI_PREFIX.sub("", s).strip().lower()
    s = _strip_trailing(s)
    if _DOI.match(s):
        osf = _OSF_DOI.match(s)
        return f"osf:{osf.group(1)}" if osf else canonical_doi(s)
    osf = _OSF_URL.match(s)
    if osf:
        return f"osf:{osf.group(1).lower()}"
    if _OSF_NODE.match(s):
        return f"osf:{s}"
    if re.match(r"^(?:https?://|www\.)", s):
        s = re.sub(r"^(?:https?://)?(?:www\.)?", "", s)
        return "url:" + s.split("#", 1)[0].rstrip("/.")
    return s or None


def _read(path, columns) -> tuple[int, set]:
    """(rows read, keys) of one ledger."""
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        missing = [c for c in columns if c not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"{path} has no column {', '.join(missing)}; found {reader.fieldnames}")
        rows, keys = 0, set()
        for row in reader:
            rows += 1
            keys.update(k for k in (normalise(row[c]) for c in columns) if k)
    return rows, keys


def _paths(root, **given) -> dict:
    root = Path(root) if root else HERE.parent
    return {name: Path(given.get(name) or root / LEDGERS[name][0]) for name in LEDGERS}


def seen_set(root=None, *, rankings=None, conjoint=None, biblio=None) -> set[str]:
    """Keys of the three ledgers. `root` is a repo root (default: this checkout); each ledger
    can also be given as an explicit path, which wins over `root`."""
    paths = _paths(root, rankings=rankings, conjoint=conjoint, biblio=biblio)
    return set().union(*(_read(paths[n], LEDGERS[n][1])[1] for n in LEDGERS))


def is_seen(seen, identifier) -> bool:
    """True when `identifier` (a DOI, a URL, an OSF node id, in any spelling) is in `seen`."""
    key = normalise(identifier)
    return key is not None and key in seen


def main(argv=None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    paths = _paths(argv[0] if argv else None)
    union, total = set(), 0
    for name, path in paths.items():
        rows, keys = _read(path, LEDGERS[name][1])
        union |= keys
        total += rows
        print(f"{path}: {rows} rows, {len(keys)} keys, {sum(k.startswith('osf:') for k in keys)} OSF")
    print(f"seen-set: {total} rows read, {len(union)} keys, "
          f"{sum(k.startswith('osf:') for k in union)} OSF keys")


if __name__ == "__main__":
    main()
