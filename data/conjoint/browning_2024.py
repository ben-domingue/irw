#!/usr/bin/env python3
"""Species recovery programmes, choice experiment in England, from
Browning, E., Christie, M., Czajkowski, M., Chalak, A., Drummond, R., Hanley, N., Jones, K. E., Kuyer, J., & Provins, A. (2024). Valuing the economic benefits of species recovery programmes. People and Nature, 6(2), 894-905.
https://doi.org/10.1002/pan3.10626
Data: Zenodo doi:10.5281/zenodo.25309709, CC BY 4.0. File read: defra_data_02.mat (MATLAB v7.3); answer codes from the comments of
defra_out.m in the same package.
Usage: python3 browning_2024.py <dir holding defra_data_02.mat> <output dir>      (needs h5py, numpy, pandas)

Online survey, 5,000 respondents, 12 tasks x 3 scenarios. Scenario C is no change, shown with its own levels, so it is a profile and
there is no opt-out; one choice in every task.
LEVEL TEXT as displayed: the file holds the text of every cell of the choice card; HTML tags are removed and line breaks become a space.
The last line of the cost cell ("Amount from 2023 to 2042") is the same in every cell and is dropped. The habitat amount of scenario C is
stored as the number 0 and kept as "0".
task = LoopInfo_<t>ordershown, the position at which design row t was shown (a permutation of 1-12 for every respondent, checked).
Each respondent saw three habitats, four tasks each (trial_habitat, the same for the three scenarios of a task).
Kept: everyone, including the 250 respondents aged 16-17 (an extra sample, cov_age_group) and the 91 who had taken part in a focus
group first (cov_from_focus_group = 1). The article leaves both out: 4,659.
Not kept: ethnicity, health, income, occupation, open answers, completion date.
"""
import re, sys
from pathlib import Path
import h5py, numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from irw_validate.conjoint import validate_conjoint_frame  # noqa: E402


class Mat:
    """Reader for numeric and `categorical` variables of a v7.3 file (class objects sit in #subsystem#/MCOS)."""
    def __init__(s, p):
        s.f = h5py.File(p, "r"); s.cell = [s.f[r] for r in s.f["#subsystem#/MCOS"][0]]
        b = s.cell[0][()].ravel().astype("u1").tobytes(); u = lambda a, z: np.frombuffer(b[a:z], "<u4")
        off = [int(v) for v in u(8, 40)]; s.names = [t.decode() for t in b[40:off[0]].split(b"\0")][:int(u(4, 8)[0])]

        def props(a, z):
            w, i, out = u(a, z), 0, []
            while i < len(w):
                k = int(w[i]); out.append({s.names[w[i + 1 + 3 * j] - 1]: (int(w[i + 2 + 3 * j]), int(w[i + 3 + 3 * j])) for j in range(k)})
                i += 1 + 3 * k; i += i % 2
            return out
        s.p1, s.obj, s.p2 = props(off[1], off[2]), u(off[2], off[3]).reshape(-1, 6), props(off[3], off[4])

    def num(s, name): return s.f[name][()].ravel()

    def cat(s, name):
        o = s.obj[int(s.f[name][()].ravel()[4])]; p = s.p1[int(o[3])] if o[3] else s.p2[int(o[4])]
        codes, names = (s.cell[p[k][1] + 2] for k in ("codes", "categoryNames"))
        names = ["".join(map(chr, s.f[r][()].ravel())) for r in names[()].ravel()]
        return np.array([names[int(k) - 1] if k else None for k in codes[()].ravel()], dtype=object)


def clean(v):
    out = {}
    for t in set(v):
        x = re.sub(r"<span.*?</span>", "", t); out[t] = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", x)).strip()
    return np.array([out[t] for t in v], dtype=object)


m = Mat(Path(sys.argv[1]) / "defra_data_02.mat"); n = 5000
order = np.array([m.num(f"LoopInfo_{t}ordershown") for t in range(1, 13)]).T
assert (np.sort(order, 1) == np.arange(1, 13)).all()
lab = lambda q, *names: np.array([dict(enumerate(names, 1)).get(k) for k in m.num(q)], dtype=object)
agree = ("Strongly agree", "Agree", "Neither agree nor disagree", "Disagree", "Strongly disagree")
imp = ("Very important", "Somewhat important", "Not important at all", "Don't know")
sure = ("Very certain", "Fairly certain", "Not very certain", "Not certain at all", "Don't know")
cov = {
    "cov_gender": lab("Q4", "male", "female", "other"),
    "cov_age_group": lab("Q3", "Under 16", "16-17", "18-24", "25-34", "35-44", "45-54", "55-64", "65+"),
    "cov_education": lab("Q32", "O levels / CSEs / GCSEs (any grades)", "A levels / AS level / higher school certificate",
                         "NVQ (Level 1 and 2). Foundation / Intermediate / Advanced GNVQ / HNC / HND",
                         "Other qualifications (e.g. City and Guilds, RSA/OCR, BTEC/Edexcel)", "First degree (e.g. BA, BSc)",
                         "Higher degree (e.g. MA, PhD, PGCE, post graduate certificates and diplomas)",
                         "Professional qualifications (teacher, doctor, dentist, architect, engineer, lawyer, etc.)", "No qualifications", "Prefer not to say"),
    "cov_region": lab("Q1", "North East", "North West", "Yorkshire and the Humber", "East Midlands", "West Midlands", "East of England", "London",
                      "South East", "South West", "None of these"),
    "cov_living_area": lab("Q7", "City or town centre", "Suburbs or housing development on edge of town", "Mainly rural area", "Other"),
    "cov_pays_bills": lab("Q2", "Solely responsible", "Jointly responsible", "Not responsible", "Don't know"),
    "cov_survey_weight": m.num("Weights"), "cov_from_focus_group": np.isnan(m.num("UUIDFG")).astype(int),
    "cov_block": m.num("Q17_Version").astype(int), "cov_habitat_design_version": m.num("HabitatDesignVersion").astype(int)}
for k, nm in enumerate(("wild_state", "working_landscapes", "unspoilt_views", "plant_variety", "wild_animals"), 1): cov["cov_important_" + nm] = lab(f"Q8r{k}", *imp)
cov["cov_aware_of_decline"] = lab("Q10", "Very aware", "Somewhat aware", "Not aware")
for k, nm in enumerate(("more_land_for_habitats", "would_change_lifestyle", "society_responsible", "people_before_nature"), 1): cov["cov_" + nm] = lab(f"Q13r{k}", *agree)
cov["cov_choices_difficult"] = lab("Q18", "Very easy", "Fairly easy", "Neither easy nor difficult", "Fairly difficult", "Very difficult")
cov["cov_certain_influences_actions"], cov["cov_certain_changes_expenditure"] = lab("Q26r1", *sure), lab("Q26r2", *sure)
out = []
for t in range(1, 13):
    q = m.num(f"Q17_{t}"); assert set(q) == {1, 2, 3}
    for j, (s, sfx) in enumerate(zip("ABC", ("", "2", "3")), 1):
        a = {"attr_wildlife_presence": clean(m.cat(f"Scenario{s}_{t}Recov{j}")), "attr_sites": clean(m.cat(f"Scenario{s}_{t}Sites{j}")),
             "attr_annual_cost": clean(m.cat(f"Scenario{s}_{t}Cost{sfx}"))}
        if j < 3: a["attr_habitat_amount"] = clean(m.cat(f"Scenario{s}_{t}HabAmt{j}"))
        else:
            assert (m.num(f"ScenarioC_{t}HabAmt3") == 0).all(); a["attr_habitat_amount"] = np.full(n, "0", dtype=object)
        out.append(pd.DataFrame({"id": np.arange(1, n + 1), "task": order[:, t - 1].astype(int), "profile": j, "choice": (q == j).astype(int), **a,
                                 "trial_habitat": m.cat(f"LoopInfo_{t}habitatpresented"), "trial_time_sec": m.num(f"Q17_Timer_{t}"), **cov}))
d = pd.concat(out).sort_values(["id", "task", "profile"])
u = d.drop_duplicates("id")
assert len(d) == 180000 and not d.filter(like="attr_").isna().any().any() and (d.groupby(["id", "task"]).choice.sum() == 1).all()
assert (u.cov_age_group == "16-17").sum() == 250 and ((u.cov_age_group != "16-17") & (u.cov_from_focus_group == 0)).sum() == 4659
rep = validate_conjoint_frame(d, label="browning_2024_species_recovery"); assert rep.ok, rep
d.to_csv(Path(sys.argv[2]) / "browning_2024_species_recovery.csv", index=False)
