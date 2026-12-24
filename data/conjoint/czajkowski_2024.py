"""
Home fixed, home mobile and mobile phone internet offers, choice experiment in Poland, from
Czajkowski, M., Zawadzki, W., Bernatek, G., & Sobolewski, M. (2024). Assessing the substitutability of mobile and fixed internet: The impact of 5G
services on consumer valuation and price elasticity. Telecommunications Policy, 48(10), 102869. https://doi.org/10.1016/j.telpol.2024.102869
Data: Zenodo doi:10.5281/zenodo.25328670, CC BY 4.0. Files read: data/data_uke_1234.csv, data/codebook.csv (value labels).
Usage: python3 czajkowski_2024.py <dir holding the two files> <output dir>      (needs pandas)

Web survey, October-November 2018, 5,204 internet users, 12 tasks x 3 labelled offers: home fixed (profile 1), home mobile (2), mobile internet (3).
"Which of the offerings in the table below would you choose for yourself and your household, if these were the only ones available to you?"
"(you can 'buy' more than one offer)"; a fourth column was "No paid internet access".
OUTCOME: several offers could be picked in one task, so this is not a pick among profiles (choice) but a 0/1 rating per offer: rating = 1 the offer was
picked, 0 it was not. A task can have 0, 1, 2 or 3 ones (4,652 / 47,268 / 9,693 / 835 tasks).
trial_no_paid_access = 1 if "No paid internet access" was marked. In 76 tasks it is marked together with one or more offers; the offers are
kept as picked, as in the authors' script. In 2 tasks (an offer picked) it is empty in the file: missing.
LEVEL TEXT: English, from the choice card and Table 1 of the working paper (University of Warsaw WP 15/2024); respondents saw Polish. The card also
translated the speed into the download time of a film, which is not in the data. Data limit 1000 in the file = Unlimited.
task = the number of the task in the file; whether that is the order shown is not said.
cov_design_block: 12 blocks, three in each batch of data collection. Blocks 4-12 hold more than one set of tasks, which the deposit does not explain.
cov_attention_pass: q53, asked to tick "Raczej sie zgadzam". cov_information_screen: q27, 1 = an information screen was shown, 0 = not.
Not kept: voivodeship, type of municipality, income, work, devices, current connections and their cost, internet use, attitudes.
CHECKS against the article: 5,204 respondents, 62,448 tasks (Table 2); women 52.1%; education 6.6 / 28.7 / 37.2 / 27.5% (Table 7). A multinomial
logit on the 8 combinations of offers, estimated from the table this script writes, gives the log-likelihood of the authors' output file, -99,052.99.
"""
import sys
from pathlib import Path
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from irw_validate.conjoint import validate_conjoint_frame  # noqa: E402

src = Path(sys.argv[1]); x = pd.read_csv(src / "data_uke_1234.csv")
cb = pd.read_csv(src / "codebook.csv", encoding="utf-8-sig").set_index("variable")["value labels"]
lab = lambda q: x[q].map({int(k): v.strip().rstrip(".") for k, v in (p.split(" = ", 1) for p in cb[q].split("; "))})
assert len(x) == 5204 and x.LP.is_unique
cov = pd.DataFrame({
    "id": x.LP, "cov_gender": x.q2.map({1: "female", 2: "male"}), "cov_birth_year": x.q4, "cov_education": lab("q5"), "cov_place_size": lab("q6"),
    "cov_household_size": x.q8, "cov_n_children": x.q9.astype("Int64"), "cov_attention_pass": (x.q53 == 2).astype(int),
    "cov_information_screen": x.q27.map({1: 1, 2: 0}), "cov_design_block": x.des, "cov_data_batch": x.baza})
rows = []
for t in range(1, 13):
    for p, name in enumerate(("Home Fixed internet", "Home Mobile internet", "Mobile internet"), 1):
        limit = x[f"transfer{t}{p}"].astype(int)
        rows.append(pd.DataFrame({
            "id": x.LP, "task": t, "profile": p, "rating": x[f"choice{t}{p}"].astype(int), "attr_internet_access": name,
            "attr_link_speed": x[f"speed{t}{p}"].astype(int).astype(str) + " Mb/s", "attr_latency": x[f"latency{t}{p}"].astype(int).astype(str) + " ms",
            "attr_data_transfer_limit": (limit.astype(str) + " GB").where(limit != 1000, "Unlimited"),
            "attr_cost": x[f"cost{t}{p}"].astype(int).astype(str) + " PLN / month", "trial_no_paid_access": x[f"choice{t}4"].astype("Int64")}))
d = pd.concat(rows).merge(cov, on="id", validate="m:1").sort_values(["id", "task", "profile"])
g = d.groupby(["id", "task"]).agg(n=("rating", "sum"), none=("trial_no_paid_access", "first"))
assert g.n.value_counts().to_dict() == {1: 47268, 2: 9693, 0: 4652, 3: 835} and (g[g.n == 0].none == 1).all()
assert ((g.n > 0) & (g.none == 1)).sum() == 76 and g.none.isna().sum() == 2 and (g[g.none.isna()].n > 0).all()
assert (cov.cov_gender == "female").mean().round(3) == .521 and cov.cov_education.value_counts(normalize=True).round(3).tolist() == [.372, .287, .275, .066]
assert len(d) == 5204 * 36 and not d.filter(regex="attr_|cov_edu|cov_place|cov_gender").isna().any().any()
rep = validate_conjoint_frame(d, label="czajkowski_2024_internet_offers"); assert rep.ok, rep
d.to_csv(Path(sys.argv[2]) / "czajkowski_2024_internet_offers.csv", index=False); print(rep, len(d))
