"""Rapidata crowd votes on pairs of AI-generated images, 2024 to 2026.

Sources: public datasets at https://huggingface.co/datasets/Rapidata/<name>, listed with their commits in SOURCES.
Licences, each read off the dataset's card: CDLA-Permissive-2.0 (https://cdla.dev/permissive-2-0/) for the
sets of 2024 and 2025, CC BY 4.0 for the votes of the 2026 benchmark. A copy of data under
CDLA-Permissive-2.0 must carry the text of that agreement or a link to it; the link is also in the dictionary rows.

Each source row is one pair of images, made from one prompt by two models, with the votes of paid crowd workers. One
table per question; one row is one vote.
  rapidata_t2i_2024_*  six models, 282 prompts; every model met every other
  rapidata_t2i_2025_*  fourteen sets pooled, each putting one new model against the older ones
  rapidata_t2i_2026_*  the text-to-image-human-feedback-benchmark

Columns beyond the standard:
  pair           one pair of images; the number is shared by the tables of a year
  prompt_id      the prompt, numbered in order of appearance within the year
  image_a, _b    the source's file name without the model's name; blank where the source does not give it, which in 2025
                 includes images nobody voted for
  set            the source dataset (2025)
  asked          which image the workers were asked for (2025 coherence; see below)
  rater_score    Rapidata's reliability score for the voter
  rater_country, rater_language
  rater_age, rater_gender   as in the source, 2025 and 2026 only; age is a group; not known = "Unknown" or blank
date = the day of the vote in UTC (the source has the time of day): all votes of 2026, about a third of those of 2024,
none of 2025.

Choices:
- winner is always the BETTER image. Where the workers were asked which image has MORE glitches, winner is the one they
  did not pick. The sets of 2025 mix the two wordings; there, asked = "better" or "worse" says which image
  the workers were asked for.
- winner = "draw" where the vote is "Neither" (79 votes, two sets of 2025).
- No rater column: most votes cannot be linked to a voter.
- The voter's occupation (2025 and 2026) is left out, and so are the prompts and the images themselves.
- No homefield column: the sources do not say on which side of the screen an image stood.
- A source row that repeats another with the very same votes is dropped.
- Not used, because every vote in them is in the 2024 sets: 700k_Human_Preference_Dataset_FLUX_SD3_MJ_DALLE3 and
  Flux_SD3_MJ_Dalle_Human_{Alignment,Coherence}_Dataset (checked vote by vote, 2026-12-24).

Usage: python3 -I rapidata_votes.py fetch <raw dir>             (only the needed parquet columns, by range request)
       python3 -I rapidata_votes.py build <raw dir> <out dir> [group ...]
"""
import ast
import collections
import csv
import datetime
import hashlib
import io
import json
import math
import re
import sys
import time
import urllib.parse
from pathlib import Path

import pyarrow.parquet as pq

HUB = "https://huggingface.co/datasets/Rapidata"
IMAGES_2025 = [
    "OpenAI-4o_t2i_human_preference",
    "Hidream_t2i_human_preference",
    "Recraft-V2_t2i_human_preference",
    "Imagen4_t2i_human_preference",
    "Ideogram-V2_t2i_human_preference",
    "OpenGVLab_Lumina_t2i_human_preference",
    "Reve-AI-Halfmoon_t2i_human_preference",
    "xAI_Aurora_t2i_human_preferences",
    "Runway_Frames_t2i_human_preferences",
    "Seedream-3_t2i_human_preference",
    "Imagen-4-ultra-24-7-25_t2i_human_preference",
    "Recraft-v3-24-7-25_t2i_human_preference",
    "HunyuanImage-2.1_t2i_human_preference",
    "Flux-2-pro_t2i_human_preference",
]
SOURCES = {  # dataset: commit
    "human-style-preferences-images": "f6f3f334b136b9887acccdaa94c17e480eb5d30c",
    "human-coherence-preferences-images": "3beae0608e871efc0b240ceb6215819c81261fd1",
    "human-alignment-preferences-images": "1d91cf62d025b48564914f588d59da3ae0cec6d8",
    "OpenAI-4o_t2i_human_preference": "f928c45dd43e935d523fcd177cc2303ce5121462",
    "Hidream_t2i_human_preference": "754c257bcf21bc0eb04c84e6c705d489cb235672",
    "Recraft-V2_t2i_human_preference": "b9bce6a101c05edd41e05e2d748653532af3a139",
    "Imagen4_t2i_human_preference": "fafed7fbfcae562e09d5714cc34c4effa7e18ec9",
    "Ideogram-V2_t2i_human_preference": "09517f95280c006b5cb96670a105ff2385ecad9f",
    "OpenGVLab_Lumina_t2i_human_preference": "c3d4a8d4ca75bf2be192810f179a30a74e170af9",
    "Reve-AI-Halfmoon_t2i_human_preference": "5b32a64a0927e7fc6fddd854d962da3a60ee3415",
    "xAI_Aurora_t2i_human_preferences": "a570bbc2290beff522ebbcbe0373728454f2810d",
    "Runway_Frames_t2i_human_preferences": "6a6d3573c5701073748e6cdab20bd4ce2d3661fd",
    "Seedream-3_t2i_human_preference": "e4fd9931e69ab235a2d982ac9d66cb7cb8e233e2",
    "Imagen-4-ultra-24-7-25_t2i_human_preference": "039aa6047043166560953cfdaf4349881021151f",
    "Recraft-v3-24-7-25_t2i_human_preference": "8ae8635af060de9ee11ae012a508832328a3b269",
    "HunyuanImage-2.1_t2i_human_preference": "631a9585f9e1566a5245deb36653389d65cd6d14",
    "Flux-2-pro_t2i_human_preference": "870480a8b412ed4a49c7ba680330580a42c00799",
    "text-to-image-human-feedback-benchmark": "1fbf36fb97f6d9dbc8848d500ed88224dac1ffc9",
}
SKIP_COLUMNS = re.compile(r"\.bytes$|^weighted_")
NAMES = [("image1_path", "image2_path"), ("image1", "image2")]
ALIAS = {"flux": "flux-1-pro", "mj": "midjourney-5.2", "stable_diffusion": "stable-diffusion-3"}  # in early file names
Q3 = ("preference", "coherence", "alignment")
SET = re.compile(r"_t2i_human_preferences?$")
# Sets whose coherence question asked for the BETTER image ("feels less weird or unnatural"); in the other sets of 2025
# it asked for the one that "has more glitches and is more likely to be AI generated".
ASKED_BETTER = {"": False, "OpenGVLab_Lumina_t2i_human_preference": True, "xAI_Aurora_t2i_human_preferences": True,
                "Runway_Frames_t2i_human_preferences": True}


def one(source, **better):
    return {"sources": [source], "votes": {q: (f"detailed_results_{q}", b) for q, b in better.items()}}


# group: sources, and for each question the source column and whether a vote goes to the better output
GROUPS = {
    "t2i_2024": {"sources": list(SOURCES)[:3], "by_name": True, "votes": {q: ("detailed_results", True) for q in Q3},
                 "one_question": {"human-style-preferences-images": "preference",
                                  "human-coherence-preferences-images": "coherence",
                                  "human-alignment-preferences-images": "alignment"}},
    "t2i_2025": {"sources": IMAGES_2025, "votes": {
        q: (f"detailed_results_{q}", ASKED_BETTER if q == "coherence" else True) for q in Q3}},
    "t2i_2026": one("text-to-image-human-feedback-benchmark", preference=True, coherence=False, alignment=True,
                    text_coherence=False),
}
EXPECTED = {  # votes per table
    "rapidata_t2i_2024_preference": 1122191, "rapidata_t2i_2024_coherence": 1144093, "rapidata_t2i_2024_alignment": 1135838,
    "rapidata_t2i_2025_preference": 1492613, "rapidata_t2i_2025_coherence": 1507907, "rapidata_t2i_2025_alignment": 1494677,
    "rapidata_t2i_2026_preference": 2214363, "rapidata_t2i_2026_coherence": 2179078, "rapidata_t2i_2026_alignment": 2185433,
    "rapidata_t2i_2026_text_coherence": 1321026}
COLUMNS = ["agent_a", "agent_b", "winner", "date", "score_a", "score_b", "pair", "prompt_id", "image_a", "image_b", "set",
           "asked", "rater_score", "rater_country", "rater_language", "rater_age", "rater_gender"]


class Remote(io.RawIOBase):
    """A file on the hub that fetches only the byte ranges it is asked for."""

    def __init__(self, session, url):
        self.session, self.url, self.pos = session, url, 0
        r = self.get("bytes=-65536")
        self.url, self.size, self.tail = r.url, int(r.headers["Content-Range"].split("/")[1]), r.content

    def get(self, span):
        for k in range(8):
            r = self.session.get(self.url, headers={"Range": span}, timeout=120)
            if r.status_code == 206:
                return r
            if r.status_code != 429 and r.status_code < 500:
                break
            time.sleep(20 * (k + 1))
        raise SystemExit(f"HTTP {r.status_code} {self.url}")

    def readable(self):
        return True

    seekable = readable

    def tell(self):
        return self.pos

    def seek(self, offset, whence=0):
        self.pos = offset + (0, self.pos, self.size)[whence]
        return self.pos

    def readinto(self, buf):
        n = min(len(buf), self.size - self.pos)
        if n <= 0:
            return 0
        t = self.pos - (self.size - len(self.tail))
        data = self.tail[t:t + n] if t >= 0 else self.get(f"bytes={self.pos}-{self.pos + n - 1}").content
        buf[:len(data)] = data
        self.pos += len(data)
        return len(data)


def fetch(raw):
    import requests
    session = requests.Session()
    session.headers["User-Agent"] = "research-dataset-search/1.0"
    for name, sha in SOURCES.items():
        out = Path(raw) / name
        out.mkdir(parents=True, exist_ok=True)
        tree, url = [], f"https://huggingface.co/api/datasets/Rapidata/{name}/tree/{sha}?recursive=true"
        while url:
            r = session.get(url, timeout=120)
            r.raise_for_status()
            tree, url = tree + r.json(), r.links.get("next", {}).get("url")
        for path in sorted(t["path"] for t in tree if t["path"].endswith(".parquet")):
            f = pq.ParquetFile(Remote(session, f"{HUB}/{name}/resolve/{sha}/{path}"), pre_buffer=True)
            s = f.metadata.schema
            cols = [c for c in (s.column(i).path for i in range(len(s))) if not SKIP_COLUMNS.search(c)]
            pq.write_table(f.read(columns=cols, use_threads=False), out / path.replace("/", "__"), compression="zstd")


def votes_of(cell):
    """The votes in one cell as (label voted for, voter's details, time)."""
    if cell is None or isinstance(cell, float):
        return []
    v = json.loads(cell) if isinstance(cell, str) else cell
    if isinstance(v, dict):
        v = v["votes"]
        if isinstance(v, str):
            v = ast.literal_eval(v)
    if v is None or isinstance(v, float):
        return []
    v = [(x["votedFor"], x.get("userDetails") or x) for x in v if x is not None]
    return [(label, u, u.get("votedAt") or u.get("timestamp")) for label, u in v]


def day(stamp):
    if not stamp:
        return ""
    t = datetime.datetime.fromisoformat(stamp)
    t = t.astimezone(datetime.timezone.utc) if t.tzinfo else t.replace(tzinfo=datetime.timezone.utc)
    if t.year == 1970:
        return ""
    return int(t.replace(hour=0, minute=0, second=0, microsecond=0).timestamp())


def score_of(u):
    s = u["userScore"] if "userScore" in u else (u.get("userScores") or {}).get("global")
    return "" if s in (None, "") or math.isnan(float(s)) else s


def clean(v):
    v = "" if v is None else urllib.parse.unquote_plus(v)
    return "" if v.lower() in ("unknown", "none", "nan", "{device_language}") else v


def short(label):
    """The file name without the model's name and the extension, where it is built as model, prompt, sample."""
    m = re.search(r"[_/](\d+_\d+)\.\w+$", label)
    return m[1] if m else label


def path_of(x):
    """A file name out of a column that may hold a string or an image struct."""
    x = x.get("path") if isinstance(x, dict) else x
    return x.rsplit("?", 1)[0] if isinstance(x, str) and len(x) < 300 else ""


def stem(label):
    """'imagen-3_9_3.jpg' or 'imagen-3/9_3.jpg' -> 'imagen-3'."""
    x = re.sub(r"(_+|/)\d+_\d+\.\w+$", "", label)
    return ALIAS.get(x, x)


def side(label, r, paths):
    """0 or 1: which of the row's two outputs the vote was for; None for a vote for neither."""
    if label == "Neither":
        return None
    if label in ("A", "B"):
        return "AB".index(label)
    flat = label.replace("/", "_")
    hits = [bool(p) and flat == p.replace("/", "_") for p in paths]
    if sum(hits) != 1:
        hits = [m == stem(label) or m.startswith(stem(label) + "-") for m in (r["model1"], r["model2"])]
    assert sum(hits) == 1, (label, r["model1"], r["model2"])
    return hits.index(True)


def build(raw, out, group):
    spec = GROUPS[group]
    tables = {q: f"rapidata_{group}_{q}" if q else f"rapidata_{group}" for q in spec["votes"]}
    prompts, pairs, seen, count = {}, {}, {}, collections.Counter()
    tmp = {q: open(Path(out) / f"{t}.tmp", "w+", newline="", encoding="utf-8") for q, t in tables.items()}
    rows = {q: csv.writer(fh, lineterminator="\n") for q, fh in tmp.items()}
    # votes, winners, columns used; then the distinct pairs, prompts, models and wordings
    stats = {q: [0, collections.Counter(), set(), set(), set(), set(), set()] for q in tables}
    for src in spec["sources"]:
        for f in sorted((Path(raw) / src).glob("*.parquet")):
            for r in pq.read_table(f).to_pylist():
                paths = [path_of(r.get(c)) for c in next((n for n in NAMES if n[0] in r), ("", ""))]
                # pairs are matched by file name where the source spreads the questions over several datasets
                key = tuple(paths) if spec.get("by_name") else (src, f.name, count["rows"])
                pid = prompts.setdefault(r["prompt"], len(prompts) + 1)
                count["rows"] += 1
                # a file name missing from the row is known only if somebody voted for it, on any question
                names = list(paths)
                for column, _ in spec["votes"].values():
                    for label, _, _ in [] if all(names) else votes_of(r.get(column)):
                        s = side(label, r, paths)
                        if s is not None and len(label) > 1 and not names[s]:
                            names[s] = label
                for q, (column, better) in spec["votes"].items():
                    if "one_question" in spec and spec["one_question"][src] != q:
                        continue
                    votes = votes_of(r.get(column))
                    if not votes:
                        continue
                    if r["model1"] == r["model2"]:
                        count[q, "same model"] += len(votes)
                        continue
                    same = repr((q, sorted((r["model1"], r["model2"])), pid, sorted(map(repr, votes))))
                    h = hashlib.blake2b(same.encode(), digest_size=16).digest()
                    if h in seen:  # the same pair with the very same votes
                        count[q, "repeated", src, seen[h]] += len(votes)
                        continue
                    seen[h] = src
                    b = better.get(src, better[""]) if isinstance(better, dict) else better
                    n = pairs.setdefault(key, len(pairs) + 1)
                    for label, u, stamp in votes:
                        s = side(label, r, paths)
                        a = 0.5 if s is None else int((s == 0) == b)
                        winner = {0: "agent_b", 0.5: "draw", 1: "agent_a"}[a]
                        row = [r["model1"], r["model2"], winner, day(stamp), a, 1 - a, n, pid,
                               *map(short, names), SET.sub("", src), "better" if b else "worse", score_of(u),
                               *(clean(u.get(k)) for k in ("country", "language")),
                               *(u.get(k) or "" for k in ("ageBucket" if "ageBucket" in u else "age", "gender"))]
                        assert row[0] and row[1]
                        rows[q].writerow(row)
                        t = stats[q]
                        t[0] += 1
                        t[1][winner] += 1
                        t[2].update(i for i, v in enumerate(row) if v != "")
                        t[3].add(n), t[4].add(pid), t[5].update(row[:2]), t[6].add(row[COLUMNS.index("asked")])
    for q, table in tables.items():
        n, wins, used, npairs, nprompts, models, asked = stats[q]
        drop = {"set"} if len(spec["sources"]) == 1 or "one_question" in spec else set()
        drop |= {"asked"} if len(asked) == 1 else set()
        keep = [i for i, c in enumerate(COLUMNS) if i in used and c not in drop]
        tmp[q].seek(0)
        with open(Path(out) / f"{table}.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow([COLUMNS[i] for i in keep])
            w.writerows([v[i] for i in keep] for v in csv.reader(tmp[q]))
        tmp[q].close()
        Path(tmp[q].name).unlink()
        dropped = {" ".join(k[1:]): v for k, v in count.items() if k[0] == q}
        print(f"{table}: {n} votes, {len(npairs)} pairs, {len(nprompts)} prompts, {len(models)} models, {dict(wins)}, "
              f"dropped {dropped}, in source {n + sum(dropped.values())}", flush=True)
        ##the family has no validator (irw_validate checks item/resp tables); structure asserted here
        assert n == EXPECTED[table], table


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        fetch(sys.argv[2])
    else:
        for g in sys.argv[4:] or GROUPS:
            build(sys.argv[2], sys.argv[3], g)
