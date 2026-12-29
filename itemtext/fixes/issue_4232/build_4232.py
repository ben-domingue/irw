"""Correct the answer labels (for three tables the wording) of 41 live item text tables.

Usage: build_4232.py OUT_DIR [TEXT_DIR]
Reads the published copies over the public Redivis API (versions pinned below; no token), or <table>.csv files from TEXT_DIR,
and writes <table>__items.csv plus changes.csv (one line per changed cell, and one per row added or dropped). resp is never touched.
It stops if a rule meets a label it does not expect, if any other cell changes, or if a label gets lost on the way.
"""
import collections, csv, io, os, sys, urllib.parse, urllib.request

def seq(prefix, numbers, suffix=""): return [f"{prefix}{n}{suffix}" for n in numbers]

# published copies used: dataset and version, then table: id
REFS = {
 "datapages.irw_text:07b6:v48_1": {"amarilla_2020_sf12": "mvk6", "assessment_time_fournier_2025_pmpuq": "d42e", "baka2023_olbi": "wrp3", "ecps_sahm_2024_vaccine": "cmev", "eeedprm_bulut_2021": "3qxq", "fatima_2025_mslq": "hxhx", "gilbert_meta_105": "5nn5", "gilbert_meta_106": "9hz9", "gilbert_meta_24": "hpga", "gilbert_meta_33": "2b96", "gilbert_meta_37": "5cjh", "gilbert_meta_42": "8bjg", "gilbert_meta_53": "tfj9", "gilbert_meta_58": "w6wg", "gilbert_meta_60": "m118", "gilbert_meta_84": "fx9d", "gilbert_meta_86": "45vj", "gilbert_meta_98": "n3mz", "lhsbrasil_couto_2023_lhs": "8q33", "mexico_2023_quality_drainage": "ahbv", "mexico_2023_quality_lightning": "wtve", "mexico_2023_quality_water": "ngg7", "mpsycho_lakes": "cqre", "mpsycho_youthdep": "gh6n", "os_tbmwtfs_schubert_2023_bmw3": "xn23", "os_tbmwtfs_schubert_2023_ipip": "q1qw", "peters_2025_att_instr_strength": "1pek", "psychotools_gratitude_gart": "ya8d", "psychotools_gratitude_gq6": "42bs", "suicide_reinbergs_2025_ghsq": "426g", "sv-maia2_randelovic_2021_maas": "mnzg", "sv-maia2_randelovic_2021_maia": "mcsx"},
 "datapages.irw_text_2:ae47:v23_0": {"lys_2020_rape_3_kpnts": "ce7d", "much_tte_2025_effort": "0hq8"},
 "datapages.irw_text_3:9g4m:v12_0": {"blanc_2024_sdi": "dpvk", "blanc_2024_sexual_assertiveness": "wh4w", "blanc_2024_sos": "me7j", "karinen_2019_immigrant_attitudes": "3nqm", "karinen_2019_sdo7": "azn3", "karinen_2019_traditionalism": "z589", "yuan_2024_trust": "q5ze", "yuan_2024_ucla": "1zfm"},
 "datapages.irw_text_4:ez5r:v1_25": {"shahi_2026_amr_practice": "3z09"},
}

# the label of code c moves to code lo + hi - c
MIRROR = {
 "amarilla_2020_sf12": [(["RMH3"], 1, 6), (["SF2"], 1, 5)],
 "assessment_time_fournier_2025_pmpuq": [(seq("pmpuq.sv.15_", [2, 4, 8, 9, 10, 11, 13, 14]), 1, 4)],
 "baka2023_olbi": [(seq("OLBI_", [1, 2, 4, 6]), 1, 4)],
 "blanc_2024_sexual_assertiveness": [(seq("AsertiviSex", [1, 2, 6, 8, 9, 10, 11, 13, 14, 19, 20, 24, 25]), 0, 4)],
 "blanc_2024_sos": [(seq("SOS", [3, 4, 6, 7, 8, 11, 13, 14, 15, 16]), 1, 7)],
 "eeedprm_bulut_2021": [(seq("q", [3, 5, 8, 9, 10]), 0, 3)],
 "fatima_2025_mslq": [(seq("Q", [33, 37, 40, 52, 57, 60, 77, 80], "r"), 1, 7)],
 "gilbert_meta_24": [(["fast_food", "candy"], 0, 1)],
 "gilbert_meta_33": [(["i_blf_lng", "i_blf_clt", "o3b1_blf6", "i_blf_qiet", "i_blf_trst"], 1, 5)],
 "gilbert_meta_58": [(["scid11now", "scid12now"], 0, 1)],
 "gilbert_meta_60": [(seq("RR", [7, 8, 9, 10]), 0, 1)],
 "gilbert_meta_86": [(["media_accurate", "media_trust", "media_inform", "trust_gov", "trust_respond", "efficacy_care", "efficacy_voice",
                       "efficacy_grasp", "norm_vote", "norm_law", "norm_court", "norm_election", "elections_fair"], 1, 6)],
 "gilbert_meta_98": [(["gq3", "gq6"], 1, 7)],
 "karinen_2019_immigrant_attitudes": [(["Imm1_R", "Imm2_R", "Imm3_R"], 1, 7)],
 "karinen_2019_sdo7": [(seq("SDO", [5, 6, 7, 8, 13, 14, 15, 16], "_R"), 1, 7)],
 "karinen_2019_traditionalism": [(["ASC1_R", "ASC4_R", "ASC5_R"], 1, 7)],
 "lhsbrasil_couto_2023_lhs": [([f"LHS_{i:02d}" for i in range(1, 21)], 1, 4)],
 "lys_2020_rape_3_kpnts": [(seq("kpnts", [3, 8, 10, 14, 16, 20, 23, 24]), 1, 5)],
 "mpsycho_youthdep": [(seq("CDI", [2, 5, 7, 8, 10, 11, 13, 15, 16, 18, 21, 24, 25], "r"), 0, 2)],
 "much_tte_2025_effort": [(["EF05"], 1, 4)],
 "os_tbmwtfs_schubert_2023_bmw3": [(["BMW3_ME_01", "BMW3_ME_03"], 0, 4)],
 "os_tbmwtfs_schubert_2023_ipip": [(seq("IPIP_E_", ["02", "04", "06", "08", "10"]) + seq("IPIP_A_", ["01", "03", "05", "07"]) + seq("IPIP_C_", ["02", "04", "06", "08"])
                                     + seq("IPIP_S_", ["02", "03", "05", "06", "07", "08", "09", "10"]) + seq("IPIP_I_", ["02", "04", "06"]), 1, 5)],
 "psychotools_gratitude_gq6": [(["gq6_3", "gq6_6"], 1, 7)],
 "shahi_2026_amr_practice": [(["41_usually_take", "44_Sick_noAM", "47_Leftove_Friend", "48_leftover_future", "49_Skipping_Dose"], 1, 4)],
 "suicide_reinbergs_2025_ghsq": [(["ghsq09r"], 1, 7)],
 "sv-maia2_randelovic_2021_maas": [(seq("MAAS_", range(1, 16)), 1, 6)],
 "sv-maia2_randelovic_2021_maia": [(seq("MAIA2_", [5, 6, 7, 8, 9, 10, 11, 12, 15]), 0, 5)],
 "yuan_2024_trust": [(["XR03", "XR04"], 1, 7)],
 "yuan_2024_ucla": [(seq("UCLA", ["01", "05", "06", "09", "10", "15", "16", "19", "20"]), 1, 4)],
}
# item: the label moves from the first code to the second
MOVE = {
 "blanc_2024_sdi": {"DeseoSex8": {1: 0}, "DeseoSex9": {1: 8}},
 "mexico_2023_quality_drainage": {i: {1: 0, 2: 1} for i in seq("p4_2_", range(1, 5))},
 "mexico_2023_quality_lightning": {i: {1: 0, 2: 1} for i in seq("p4_3_", range(1, 4))},
 "mexico_2023_quality_water": {i: {1: 0, 2: 1} for i in seq("p4_1_", range(1, 8))},
}
# the labels keep their order and take the codes 1, 2, 3, 4, 5
CLOSE_GAPS = {"gilbert_meta_84": seq("conspiracy_item", range(1, 6))}
# new label text for a code
NOT_STRONG = "Any answer other than strongly agree"
UNHEARD = "Did not name {}, or had not heard of AIDS"
RELABEL = {
 "gilbert_meta_105": {i: {0: NOT_STRONG, 1: "Strongly agree"} for i in ["frndtalk", "frndshare", "frndrely", "frndhelp", "famhelp", "famdecide", "famsupport", "famtalk"]},
 "gilbert_meta_106": {i: {0: NOT_STRONG} for i in ["famtrust", "famlisten", "famimport", "posimpact", "famcare"]},
 "gilbert_meta_37": {"aids_touch": {1: "Did not name touching an infected person", 0: "Named touching an infected person, or had not heard of AIDS"},
                     "aids_sex": {0: UNHEARD.format("unsafe sex with multiple partners")}, "aids_needle": {0: UNHEARD.format("an infected needle")},
                     "aids_blood": {0: UNHEARD.format("blood transfusion")}, "aids_pregnant": {0: UNHEARD.format("pregnant mother to her child")},
                     "nightblindness_nutrition": {0: "Did not name lack of nutrition, or had not heard of night blindness"},
                     "nightblindness_curable": {0: "No, or had not heard of night blindness"}},
 "gilbert_meta_53": {**{f"q515{c}": {1: "Agree", 0: "Disagree or can't say"} for c in "cdefgin"}, **{f"q515{c}": {1: "Disagree or can't say", 0: "Agree"} for c in "abhjklm"}},
 "gilbert_meta_42": {**{i: {c: f"{7 - c} day{'' if c == 6 else 's'}" for c in range(8)} for i in [*seq("phq_", range(1, 10)), "stress_b", "stress_c"]},
                     "stress_a_index": {c: f"{c} day{'' if c == 1 else 's'}" for c in range(8)}},
}
# the question that was asked, where the published one belongs to another form or to the item before (Hussam et al. 2022, online appendix, page 21 and Table A2)
PROMPT = {"gilbert_meta_42": {**dict.fromkeys(seq("phq_", range(1, 10)), "How many days out of the last 7 days did you:"),
                              **dict.fromkeys(["stress_b", "stress_c"], "How many of the last 7 days have you")}}
# a scale named in another column that would now say the opposite of the labels
INSTRUMENT = {"lhsbrasil_couto_2023_lhs": ("(1 = Strongly disagree; 4 = Strongly agree)", "(1 = Strongly agree; 4 = Strongly disagree)")}
# item: the item whose wording (and labels) belongs to it
WORDING = {
 "ecps_sahm_2024_vaccine": {f"vaccine_attitudes_{a}_0neutral": f"vaccine_attitudes_{b}_0neutral" for a, b in {9: 2, 2: 3, 3: 4, 4: 5, 5: 6, 6: 9}.items()},
 "eeedprm_bulut_2021": {"q1": "q7", "q2": "q3", "q3": "q9", "q6": "q10", "q7": "q1", "q9": "q6", "q10": "q2"},
 "mpsycho_lakes": {"cog1": "aff1", "cog2": "cog1", "cog3": "aff2", "cog4": "cog2", "cog5": "aff4", "cog6": "aff3", "aff1": "phy1", "aff2": "aff5", "aff3": "phy2",
                   "aff4": "cog3", "aff5": "cog4", "aff7": "cog5", "phy1": "phy3", "phy2": "cog6", "phy3": "aff7"},
}
LABELS = ("option_text", "option_text_translated"); TEXTS = ("item_text", "item_text_translated")
EMPTY = (None, "", "NA")
def free(table): return (*TEXTS, *LABELS, *(["section_prompt"] if table in PROMPT else []), *(["instrument"] if table in INSTRUMENT else []))   # the only columns a rule may change

def num(x):
    try: return float(x)
    except (TypeError, ValueError): return None

def fix(table, rows):
    """Returns the corrected rows. A row added for a code that had none copies the item's own cells."""
    rows = [dict(r) for r in rows]; col = [c for c in LABELS if c in rows[0]]; items = {r["item"] for r in rows}
    def of(item): return [r for r in rows if r["item"] == item and num(r["resp"]) is not None]
    if table in WORDING:
        src = {i: [dict(r) for r in rows if r["item"] == i] for i in items}
        for new, old in WORDING[table].items():
            assert new in items and old in items, (table, new, old)
            lab = {num(r["resp"]): r for r in src[old]}
            for r in rows:
                if r["item"] == new:
                    for c in TEXTS:
                        if c in r: r[c] = src[old][0][c]
                    if table == "mpsycho_lakes":
                        for c in col: r[c] = lab[num(r["resp"])][c] if num(r["resp"]) in lab else ""
    for names, lo, hi in MIRROR.get(table, []):
        for i in names:
            g = of(i); assert g, (table, i); old = {num(r["resp"]): {c: r[c] for c in col} for r in g}
            assert set(old) <= set(range(lo, hi + 1)) and any(old.get(e, {}).get("option_text") not in EMPTY for e in (lo, hi)), (table, i, old)
            for r in g:
                for c in col: r[c] = old.get(lo + hi - num(r["resp"]), {}).get(c, "")
            for code, lab in old.items():   # a label whose mirrored code has no row yet
                if lab["option_text"] not in EMPTY and lo + hi - code not in old: rows.append({**g[0], "resp": f"{lo + hi - code:g}", **lab})
    if table in MOVE or table in CLOSE_GAPS:
        for i in (MOVE[table] if table in MOVE else CLOSE_GAPS[table]):
            g = of(i); old = {num(r["resp"]): {c: r[c] for c in col} for r in g if r["option_text"] not in EMPTY}; blanks = len(old) < len(g)
            to = MOVE[table][i] if table in MOVE else {c: k for k, c in enumerate(sorted(old), 1)}
            new = {to.get(c, c): lab for c, lab in old.items()}; assert len(new) == len(old), (table, i, old)
            keep = {**g[0]}; free_code = lambda r: r["item"] == i and num(r["resp"]) in old and num(r["resp"]) not in new
            if blanks:   # the table lists codes without a label, so the freed code stays as one of them
                for r in filter(free_code, g): r.update({c: "NA" for c in col})
            else: rows[:] = [r for r in rows if not free_code(r)]
            have = {num(r["resp"]): r for r in of(i)}
            for c, lab in new.items():
                if c in have: have[c].update(lab)
                else: rows.append({**keep, "resp": f"{c:g}", **lab})
    for i, new in RELABEL.get(table, {}).items():
        assert i in items, (table, i); have = {num(r["resp"]): r for r in of(i)}; keep = next(r for r in rows if r["item"] == i)
        if table == "gilbert_meta_53": rows[:] = [r for r in rows if not (r["item"] == i and num(r["resp"]) in (2, 3))]
        for c, lab in new.items():
            r = have.get(c)
            if r is None: r = {**keep, "resp": f"{c:g}"}; rows.append(r)
            r["option_text"] = lab
            if "option_text_translated" in r: r["option_text_translated"] = ""
    for r in rows:
        if r["item"] in PROMPT.get(table, {}): r["section_prompt"] = PROMPT[table][r["item"]]
        if table in INSTRUMENT:
            assert INSTRUMENT[table][0] in r["instrument"], table
            r["instrument"] = r["instrument"].replace(*INSTRUMENT[table])
    return rows

def compare(t, old, new, head):
    """What changed, as lines for changes.csv. Stops at anything a rule may not do."""
    key = lambda r: (r.get("section_id", ""), r["item"], num(r["resp"])); FREE = free(t); log = []
    A, B = {key(r): r for r in old}, {key(r): r for r in new}; assert len(A) == len(old) and len(B) == len(new), t
    line = lambda k, c, a, b: log.append(dict(table=t, item=k[1], resp="" if k[2] is None else f"{k[2]:g}", column=c, before=a, after=b))
    for k in sorted(set(A) | set(B), key=str):
        if k not in B:   # only codes nobody used are dropped: verify_4232.py looks at the answers
            assert t in MOVE or t in CLOSE_GAPS or t == "gilbert_meta_53", (t, k); line(k, "(row)", A[k]["option_text"], "dropped")
        elif k not in A:
            like = next(r for r in old if r["item"] == k[1]); assert all(B[k][c] == like[c] for c in head if c not in (*FREE, "resp")), (t, k)
            line(k, "(row)", "added", B[k]["option_text"])
        else:
            assert all(A[k][c] == B[k][c] for c in head if c not in FREE), (t, k)
            for c in FREE:
                a, b = A[k].get(c, ""), B[k].get(c, "")
                if c in head and (a or "") != (b or "") and not (a in EMPTY and b in EMPTY): line(k, c, a, b)
    if t not in RELABEL and t != "mpsycho_lakes":   # no label is lost or invented
        count = lambda rows: collections.Counter((r["item"], r["option_text"]) for r in rows if r["option_text"] not in EMPTY); assert count(old) == count(new), t
    texts = lambda rows: collections.Counter({r["item"]: r["item_text"] for r in rows}.values()); assert texts(old) == texts(new), t
    return log

TABLES = sorted({*MIRROR, *MOVE, *CLOSE_GAPS, *RELABEL, *WORDING})

def read(table, folder=None):
    if folder: text = open(f"{folder}/{table}.csv", encoding="utf-8", newline="").read()
    else:
        ds, i = next((d, t[table]) for d, t in REFS.items() if table in t)
        ref = urllib.parse.quote(f"{ds}.{table.replace('-', '_')}_items:{i}", safe=":._-")
        text = urllib.request.urlopen(f"https://redivis.com/api/v1/tables/{ref}/rows?format=csv", timeout=120).read().decode()
    rd = csv.DictReader(io.StringIO(text, newline="")); return list(rd), rd.fieldnames

if __name__ == "__main__":
    out, src = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else None); os.makedirs(out, exist_ok=True); log = []
    for t in TABLES:
        old, head = read(t, src)
        new = fix(t, old); changed = compare(t, old, new, head); log += changed
        with open(f"{out}/{t}__items.csv", "w", encoding="utf-8", newline="") as f: w = csv.DictWriter(f, head); w.writeheader(); w.writerows(new)
        print(f"{t:45} items changed {len({x['item'] for x in changed}):3}")
    with open(f"{out}/changes.csv", "w", encoding="utf-8", newline="") as f: w = csv.DictWriter(f, list(log[0])); w.writeheader(); w.writerows(log)
    rows = sum(x["column"] == "(row)" for x in log)
    print(len(TABLES), "tables,", len({(x['table'], x['item']) for x in log}), "items,", len(log) - rows, "cells changed,", rows, "rows added or dropped")
