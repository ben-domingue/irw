#!/usr/bin/env python3
# Source: https://zenodo.org/records/24344911
# DOI: 10.5281/zenodo.24344911 (data)
#   Darnawan SL, Tjin VU (2026). Survey Data on Factors Influencing Behavioral Intention to Use Instant Messaging App for
#   Transactions [Data set]. Zenodo.
# License: CC BY 4.0
# Data: Raw_Quesionnaire_Data.xlsx, 403 Indonesian WhatsApp users, August 2026, 1-6. Six scales of five items:
#   interactivity (IN), information quality (IQ), perceived security (PS), trust (TR), perceived deception risk (PDR),
#   behavioral intention (BI). Item names are the bracketed codes that open each column header.
# Covariates: gender, age band, time using WhatsApp for transactions, transactions in the last week, suspected fraud;
#   Indonesian labels translated.
# PII: none (11 non-item columns examined).
# Item text: not shipped -- the column headers are the Indonesian statements; the scales are adapted from published
#   instruments the deposit does not name.
# Screens: 0 repeated answer rows and 1 straight-lined rows over all item columns; pinned below.
import io
import sys
from pathlib import Path

import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from irw_validate._checks import run_qc  # noqa: E402

OUT = REPO_ROOT / "automated_finding" / "irw_output"
OUT.mkdir(parents=True, exist_ok=True)
URL = "https://zenodo.org/api/records/24344911/files/Raw_Quesionnaire_Data.xlsx/content"
N_ROWS = 403
EXPECTED_DUP_ROWS = 0
EXPECTED_STRAIGHTLINERS = 1
BLOCKS = {
    "darnawan_2026_interactivity": [
        "IN1", "IN2", "IN3", "IN4", "IN5"],
    "darnawan_2026_info_quality": [
        "IQ1", "IQ2", "IQ3", "IQ4", "IQ5"],
    "darnawan_2026_perceived_security": [
        "PS1", "PS2", "PS3", "PS4", "PS5"],
    "darnawan_2026_seller_trust": [
        "TR1", "TR2", "TR3", "TR4", "TR5"],
    "darnawan_2026_deception_risk": [
        "PDR1", "PDR2", "PDR3", "PDR4", "PDR5"],
    "darnawan_2026_intention": [
        "BI1", "BI2", "BI3", "BI4", "BI5"],
}
PERMITTED = {
    "darnawan_2026_interactivity": list(range(1, 7)),
    "darnawan_2026_info_quality": list(range(1, 7)),
    "darnawan_2026_perceived_security": list(range(1, 7)),
    "darnawan_2026_seller_trust": list(range(1, 7)),
    "darnawan_2026_deception_risk": list(range(1, 7)),
    "darnawan_2026_intention": list(range(1, 7)),
}
# source column -> (covariate, value map or None to keep the source value)
COVS = {
    'Jenis Kelamin': ('cov_gender', {'Perempuan': 'female', 'Laki-Laki': 'male'}),
    'Usia': ('cov_age_band', {'26-35 Tahun': '26-35', '18-25 Tahun': '18-25', '36-45 Tahun': '36-45', '> 45 Tahun': 'over 45'}),
    'Sudah berapa lama Anda menggunakan WhatsApp sebagai media transaksi?': ('cov_whatsapp_shopping_duration', {'7-12 bulan': '7-12 months', '> 12 bulan': 'over 12 months', '1-6 bulan': '1-6 months', '< 1 bulan': 'under 1 month'}),
    'Dalam seminggu terakhir, berapa kali Anda melakukan transaksi melalui WhatsApp?': ('cov_transactions_last_week', {'1-2 kali': '1-2', '3-5 kali': '3-5', '> 5 kali': 'over 5', 'Tidak ada': 'none'}),
    'Apakah Anda pernah mengalami atau menduga adanya upaya penipuan saat sedang bertransaksi melalui WhatsApp?': ('cov_suspected_fraud', {'Ya, pernah': 'yes', 'Tidak pernah': 'no'}),
}
NOT_CARRIED = {
    'Timestamp': 'timestamp',
    'Apakah Anda bersedia untuk mengisi kuesioner ini secara sukarela?': 'screening question, constant',
    'Apakah Anda pengguna aplikasi WhatsApp?': 'screening question, constant',
    'Apakah Anda pernah menggunakan WhatsApp untuk bertransaksi (misalnya untuk membeli suatu produk) minimal sekali?': 'screening question, constant',
    'Kategori produk apa saja yang pernah Anda beli melalui WhatsApp? (Pilih semua yang sesuai)': 'multiple-choice list',
    'Selain melalui WhatsApp, platform digital apa saja yang pernah Anda gunakan untuk berbelanja? (Pilih semua yang sesuai)': 'multiple-choice list',
}


def load():
    r = requests.get(URL, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    d = pd.read_excel(io.BytesIO(r.content))
    d.columns = [str(c).strip() for c in d.columns]
    d = d.rename(columns={c: c.split("]")[0].strip("[ ") for c in d.columns if c.startswith("[")})
    return d


def main():
    d = load()
    assert len(d) == N_ROWS, len(d)
    items_all = [c for v in BLOCKS.values() for c in v]
    assert len(items_all) == len(set(items_all)), "item in two tables"
    unbalanced = set(d.columns) - set(items_all) - set(COVS) - set(NOT_CARRIED)
    assert not unbalanced, ("source columns neither shipped nor explained", unbalanced)
    num = d[items_all].apply(pd.to_numeric, errors="raise")
    d[items_all] = num
    full = num.dropna(how="all")
    assert int(full.duplicated().sum()) == EXPECTED_DUP_ROWS, int(full.duplicated().sum())
    straight = int((full.nunique(axis=1) == 1).sum())
    assert straight == EXPECTED_STRAIGHTLINERS, straight
    d["id"] = range(1, len(d) + 1)
    covs = []
    for src, (cov, mapping) in COVS.items():
        d[cov] = d[src] if mapping is None else d[src].map(mapping)
        assert d[cov].notna().sum() == d[src].notna().sum(), ("unmapped covariate value", cov)
        covs.append(cov)
    for c, why in NOT_CARRIED.items():
        print(f"not carried: {c!r} -- {why}")
    for name, items in BLOCKS.items():
        assert len(name) <= 40 and len(items) >= 3, name
        perm = PERMITTED[name]
        t = d[["id"] + covs + items].melt(id_vars=["id"] + covs, var_name="item", value_name="resp")
        t = t.dropna(subset=["resp"])
        assert t["resp"].isin(perm).all(), (name, sorted(t.resp.unique()))
        t["resp"] = t["resp"].astype(int)
        t = t[["id", "item", "resp"] + covs].sort_values(["id", "item"])
        assert t.id.nunique() >= 100, name
        fails = [c for c in run_qc(t, permitted_values=perm) if c.status == "fail"]
        assert not fails, (name, fails)
        t.to_csv(OUT / f"{name}.csv", index=False)
        print(name, len(t), t.id.nunique(), t.item.nunique())


if __name__ == "__main__":
    main()
