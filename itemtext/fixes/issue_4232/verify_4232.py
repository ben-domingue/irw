"""Check the corrected item text against the answers (published response tables, public Redivis API, no token).

Usage: verify_4232.py OUT_DIR [RESP_DIR]      (needs pandas and numpy; OUT_DIR is the folder build_4232.py wrote)
1  every code people used has a row, for all items of the 41 tables, and in the corrected items no answer lies outside the labelled codes
2  keys.csv says which way each item of a scale points when its wording is read together with its label. With the corrected labels
   the items of a scale must agree at least as well as with the published ones (average correlation, 28 scales)
Not covered by 2: 13 tables without a scale in keys.csv, and lhsbrasil, maas and gilbert_meta_86, where every keyed item was turned, so the number cannot change.
Those rest on the source named in fixes.csv.
"""
import collections, csv, io, os, sys, urllib.parse, urllib.request
import numpy as np, pandas as pd
REFS = {
 "datapages.item_response_warehouse:as2e:v88_0": {"ecps_sahm_2024_vaccine": "zt1f", "eeedprm_bulut_2021": "thhd", "gilbert_meta_24": "kk9a", "gilbert_meta_33": "j2sn", "gilbert_meta_37": "25p4", "gilbert_meta_42": "m0d6", "gilbert_meta_53": "h063", "gilbert_meta_58": "fv6z", "gilbert_meta_60": "tg0f", "gilbert_meta_84": "prrk", "gilbert_meta_86": "3cj7", "gilbert_meta_98": "ey0j", "lys_2020_rape_3_kpnts": "tkwy", "mpsycho_lakes": "c735", "mpsycho_youthdep": "16pk", "much_tte_2025_effort": "7zam", "os_tbmwtfs_schubert_2023_bmw3": "h8cw", "os_tbmwtfs_schubert_2023_ipip": "n713", "sv-maia2_randelovic_2021_maas": "a15h", "sv-maia2_randelovic_2021_maia": "c4mc"},
 "datapages.item_response_warehouse_13:f79t:v3_0": {"shahi_2026_amr_practice": "n5p6"},
 "datapages.item_response_warehouse_2:epbx:v41_0": {"assessment_time_fournier_2025_pmpuq": "tx2j", "gilbert_meta_105": "y0nx", "gilbert_meta_106": "kc7b", "lhsbrasil_couto_2023_lhs": "2da5", "mexico_2023_quality_drainage": "tf8q", "mexico_2023_quality_lightning": "wqvf", "mexico_2023_quality_water": "wqqx", "psychotools_gratitude_gq6": "ebvg", "suicide_reinbergs_2025_ghsq": "sey2"},
 "datapages.item_response_warehouse_3:5xaj:v20_0": {"baka2023_olbi": "1jpg", "fatima_2025_mslq": "jrn7"},
 "datapages.item_response_warehouse_4:980f:v19_0": {"amarilla_2020_sf12": "988e"},
 "datapages.item_response_warehouse_6:fpe6:v9_0": {"yuan_2024_trust": "mc0r", "yuan_2024_ucla": "xnd3"},
 "datapages.item_response_warehouse_7:ej0d:v3_0": {"blanc_2024_sdi": "cyz9", "blanc_2024_sexual_assertiveness": "skk1", "blanc_2024_sos": "86ph", "karinen_2019_immigrant_attitudes": "nmpb", "karinen_2019_sdo7": "scpd", "karinen_2019_traditionalism": "9k9m"},
}

HERE = os.path.dirname(os.path.abspath(__file__)); out = sys.argv[1]; folder = sys.argv[2] if len(sys.argv) > 2 else None
def num(x):
    try: return float(x)
    except (TypeError, ValueError): return None
def answers(t):
    if folder: src = f"{folder}/{t}.csv"
    else:
        ds, i = next((d, x[t]) for d, x in REFS.items() if t in x); ref = urllib.parse.quote(f"{ds}.{t.replace('-', '_')}:{i}", safe=":._-")
        src = io.BytesIO(urllib.request.urlopen(f"https://redivis.com/api/v1/tables/{ref}/rows?format=csv", timeout=600).read())
    r = pd.read_csv(src, low_memory=False, dtype={"item": str}); r["resp"] = pd.to_numeric(r.resp, errors="coerce"); return r.dropna(subset=["resp"])
changed = collections.defaultdict(set)
for r in csv.DictReader(open(f"{out}/changes.csv", encoding="utf-8")): changed[r["table"]].add(r["item"])
keys = collections.defaultdict(dict)
for r in csv.DictReader(open(f"{HERE}/keys.csv", encoding="utf-8")): keys[r["table"]][r["item"]] = (int(r["direction_by_published_label"]), int(r["direction_by_corrected_label"]))
ok, before, after, n = True, [], [], 0
for t in sorted(changed):
    a = answers(t); lab = collections.defaultdict(list); row = collections.defaultdict(set)
    for r in csv.DictReader(open(f"{out}/{t}__items.csv", encoding="utf-8")):
        row[r["item"]].add(num(r["resp"]))
        if r["option_text"] not in ("", "NA") and num(r["resp"]) is not None: lab[r["item"]].append(num(r["resp"]))
    outside = sum(int(((v < min(lab[i])) | (v > max(lab[i]))).sum()) for i in changed[t] if len(lab[i]) > 1 for v in [a[a.item == i].resp]); n += int(a.item.isin(changed[t]).sum())
    norow = sum(int((~a[a.item == i].resp.isin(row[i])).sum()) for i in row)
    line = f"{t:42} items {len(changed[t]):3}  answers without a row {norow}, outside the labels {outside}"; good = outside == norow == 0
    if t in keys:
        ix = [c for c in ("id", "wave") if c in a]; W = a.drop_duplicates(ix + ["item"]).pivot(index=ix, columns="item", values="resp"); it = [i for i in keys[t] if i in W and W[i].std() > 0]
        C = W[it].corr(min_periods=30).values; iu = np.triu_indices(len(it), 1)
        b, c = (float(np.nanmean((C * np.outer(k, k))[iu])) for k in zip(*(keys[t][i] for i in it))); before.append(b); after.append(c); good &= c >= b - 1e-9; line += f"  scale of {len(it)}: {b:5.2f} -> {c:.2f}"
    ok &= good; print(line, "" if good else "  <-- LOOK")
print(f"{len(changed)} tables, {sum(map(len, changed.values()))} items, {n:,} answers | {len(before)} scales, median correlation {np.median(before):.2f} -> {np.median(after):.2f}, higher in {sum(c > b + 1e-9 for b, c in zip(before, after))}")
print("VERDICT:", "PASS" if ok else "FAIL")
