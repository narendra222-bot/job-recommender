"""Compute the evaluation numbers from the database (grades + skill labels)."""

from collections import defaultdict
from itertools import combinations

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import EvalProfile, Feedback, Resume, SkillLabel
from ..ranking.profile import build_profile
from ..ranking.recommender import Recommender
from .metrics import (
    cohen_kappa,
    combine_grades,
    mcnemar_exact,
    mean,
    mrr,
    ndcg_at,
    paired_bootstrap,
    precision_at,
    prf,
    recall_at,
    top1_hit,
    wilson,
)
from .rankers import CONFIGS, LABELS, rank

COMPARE = [("bm25", "hybrid"), ("minilm", "hybrid"), ("hybrid", "hybrid_skills"), ("hybrid_skills", "rerank")]


def load_grades(session: Session) -> tuple[dict[int, dict[int, int]], dict]:
    """Final grade per (resume, job), plus agreement between graders."""
    profiles = {p.resume_id for p in session.scalars(select(EvalProfile)).all()}
    rows = session.scalars(select(Feedback).where(Feedback.kind == "grade")).all()
    by_pair: dict[tuple[int, int], dict[str, int]] = defaultdict(dict)
    for r in rows:
        if r.resume_id in profiles:
            by_pair[(r.resume_id, r.job_id)][r.grader] = r.value
    final: dict[int, dict[int, int]] = defaultdict(dict)
    for (rid, jid), g in by_pair.items():
        final[rid][jid] = combine_grades(list(g.values()))

    graders = sorted({g for v in by_pair.values() for g in v})
    agreement = []
    for a, b in combinations(graders, 2):
        shared = [(v[a], v[b]) for v in by_pair.values() if a in v and b in v]
        if len(shared) >= 5:
            xs, ys = zip(*shared)
            agreement.append({"graders": [a, b], "pairs": len(shared),
                              "exact_agreement": sum(x == y for x, y in shared) / len(shared),
                              "kappa": cohen_kappa(list(xs), list(ys))})
    stats = {"graders": graders, "graded_pairs": len(by_pair), "agreement": agreement,
             "relevant_pairs": sum(1 for g in final.values() for v in g.values() if v >= 2)}
    return final, stats


def ranking_report(session: Session, rec: Recommender, configs: list[str] | None = None, k: int = 10) -> dict:
    grades, grade_stats = load_grades(session)
    configs = configs or CONFIGS
    per: dict[str, dict[str, list]] = {c: defaultdict(list) for c in configs}
    profiles_used = []
    for rid, g in sorted(grades.items()):
        if not any(v >= 2 for v in g.values()):
            continue  # nothing relevant: NDCG is undefined, skip like standard IR practice
        resume = session.get(Resume, rid)
        profile = build_profile([(s.name, s.text) for s in resume.sections], {s.skill_id: s.label for s in resume.skills})
        profiles_used.append(rid)
        for c in configs:
            ranked = rank(rec, profile, c, k)
            m = per[c]
            m["p5"].append(precision_at(ranked, g, 5))
            m["r10"].append(recall_at(ranked, g, 10))
            m["mrr"].append(mrr(ranked, g))
            m["ndcg10"].append(ndcg_at(ranked, g, 10))
            m["top1"].append(top1_hit(ranked, g))

    n = len(profiles_used)
    table = []
    for c in configs:
        m = per[c]
        hits = sum(m["top1"])
        table.append({"config": c, "label": LABELS[c], "p5": mean(m["p5"]), "r10": mean(m["r10"]), "mrr": mean(m["mrr"]),
                      "ndcg10": mean(m["ndcg10"]), "top1": hits, "top1_ci": wilson(hits, n) if n else None})
    tests = []
    for a, b in COMPARE:
        if a in per and b in per and n:
            boot = paired_bootstrap([x or 0.0 for x in per[a]["ndcg10"]], [x or 0.0 for x in per[b]["ndcg10"]])
            tests.append({"from": a, "to": b, "ndcg10": boot, "top1": mcnemar_exact(per[a]["top1"], per[b]["top1"])})
    return {"profiles": n, "profile_ids": profiles_used, "k": k, "grades": grade_stats, "table": table, "tests": tests}


def skill_report(session: Session) -> dict:
    labels = session.scalars(select(SkillLabel)).all()
    by_annotator: dict[str, dict[int, dict[str, str]]] = defaultdict(lambda: defaultdict(dict))
    for lab in labels:
        by_annotator[lab.annotator][lab.resume_id][lab.skill_id] = lab.verdict

    per_annotator = {}
    for ann, resumes in by_annotator.items():
        tp = fp = fn = unlabelled = 0
        for rid, verdicts in resumes.items():
            resume = session.get(Resume, rid)
            extracted = {s.skill_id for s in resume.skills} if resume else set()
            tp += sum(1 for s in extracted if verdicts.get(s) == "correct")
            fp += sum(1 for s in extracted if verdicts.get(s) == "wrong")
            unlabelled += sum(1 for s in extracted if s not in verdicts)
            fn += sum(1 for v in verdicts.values() if v == "missed")
        per_annotator[ann] = {**prf(tp, fp, fn), "resumes": len(resumes), "unlabelled_extracted": unlabelled}

    total = prf(*(sum(v[x] for v in per_annotator.values()) for x in ("tp", "fp", "fn")))
    agreement = []
    for a, b in combinations(sorted(by_annotator), 2):
        xs, ys = [], []
        for rid in set(by_annotator[a]) & set(by_annotator[b]):
            for sid in set(by_annotator[a][rid]) & set(by_annotator[b][rid]):
                xs.append(by_annotator[a][rid][sid])
                ys.append(by_annotator[b][rid][sid])
        if len(xs) >= 5:
            agreement.append({"annotators": [a, b], "items": len(xs), "kappa": cohen_kappa(xs, ys)})
    return {"overall": total, "per_annotator": per_annotator, "agreement": agreement}


def fmt(x, digits: int = 3) -> str:
    return "–" if x is None else f"{x:.{digits}f}"


def to_markdown(r: dict, s: dict, catalogue: dict | None = None) -> str:
    out = ["# Evaluation report", ""]
    g = r["grades"]
    out += [f"Profiles used: **{r['profiles']}** · graded pairs: {g['graded_pairs']} · relevant pairs (grade ≥ 2): "
            f"{g['relevant_pairs']} · graders: {', '.join(g['graders']) or '–'}", ""]
    out += ["## Ranking", "", "| Setup | P@5 | R@10 | MRR | NDCG@10 | Top-1 |", "|---|---|---|---|---|---|"]
    for row in r["table"]:
        out.append(f"| {row['label']} | {fmt(row['p5'])} | {fmt(row['r10'])} | {fmt(row['mrr'])} | {fmt(row['ndcg10'])} "
                   f"| {row['top1']}/{r['profiles']} |")
    out += ["", "### Significance (paired bootstrap on NDCG@10, exact McNemar on top-1)", "",
            "| Change | ΔNDCG@10 | 95% CI | p | top-1 fixes / breaks | McNemar p |", "|---|---|---|---|---|---|"]
    for t in r["tests"]:
        b, m = t["ndcg10"], t["top1"]
        out.append(f"| {LABELS[t['from']]} → {LABELS[t['to']]} | {fmt(b['delta'])} | [{fmt(b['ci'][0])}, {fmt(b['ci'][1])}] "
                   f"| {fmt(b['p'])} | {m['fixes']} / {m['breaks']} | {fmt(m['p'])} |")
    if g["agreement"]:
        out += ["", "### Grader agreement", ""]
        for a in g["agreement"]:
            out.append(f"- {a['graders'][0]} vs {a['graders'][1]}: {a['pairs']} shared pairs, exact agreement "
                       f"{a['exact_agreement']:.0%}, Cohen's κ = {fmt(a['kappa'], 2)}")
    o = s["overall"]
    out += ["", "## Skill extraction (skill-level, per resume)", "",
            f"TP {o['tp']} · FP {o['fp']} · FN {o['fn']} → precision **{fmt(o['precision'])}**, recall "
            f"**{fmt(o['recall'])}**, F1 **{fmt(o['f1'])}**", ""]
    for ann, v in s["per_annotator"].items():
        out.append(f"- {ann}: {v['resumes']} resumes, F1 {fmt(v['f1'])}"
                   + (f" ({v['unlabelled_extracted']} extracted skills not labelled)" if v["unlabelled_extracted"] else ""))
    for a in s["agreement"]:
        out.append(f"- Agreement {a['annotators'][0]} vs {a['annotators'][1]}: {a['items']} items, κ = {fmt(a['kappa'], 2)}")
    if catalogue:
        out += ["", "## Learning catalogue", "",
                f"{catalogue['verified_links']} of {catalogue['unique_links']} links passed the last link check. "
                "Roadmaps only show verified links, so no invented resource can reach a student."]
    out += ["", "Note: jobs nobody graded count as grade 0. Profiles with no relevant job are skipped."]
    return "\n".join(out) + "\n"
