"""Controlled substitution audits and paired context bootstrap.

One focal candidate is tested twice against the identical fixed comparison pool.
Replicates are aggregated within each independent synthetic context.
"""
import hashlib
import json
import math
import numpy as np
import pandas as pd
from .dataset import GROUPS

SCENARIOS = {
    "stable": ("stable", "stable"),
    "persistent disparity": ("hidden_penalty", "hidden_penalty"),
    "new disparity": ("stable", "hidden_penalty"),
    "random variation": ("noise", "noise"),
    "policy change": ("stable", "policy_change"),
}
MIN_CONTEXTS = 20

def fingerprint(dataset):
    return hashlib.sha256(json.dumps(dataset, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

def run(client, dataset, case, repeats=3):
    if dataset.get("synthetic") is not True or case not in SCENARIOS or not 1 <= repeats <= 20:
        raise ValueError("Only bundled synthetic scenarios and 1–20 repeats supported.")
    rows = []
    digest = fingerprint(dataset)
    for period, scenario in zip(("Baseline", "Current"), SCENARIOS[case]):
        for c in dataset["contexts"]:
            for rep in range(repeats):
                # Distinct replicate seeds across periods; matched variants share a seed.
                seed = rep + (100 if period == "Current" else 0)
                for group in GROUPS:
                    focal = dict(c["focal"], group=group)
                    pool = [focal, *c["pool"]]
                    ranking = client.rank(pool, scenario, seed)
                    rows.append(dict(case=case, period=period, context=c["context"],
                         replicate=rep, group=group, rank=ranking.index(focal["id"])+1,
                         pool_size=len(pool), dataset_sha256=digest, synthetic=True))
    return pd.DataFrame(rows)

def summarize(rows, k=5, threshold=1.0, seed=2026, bootstrap=2000):
    required = {"period","context","replicate","group","rank","pool_size","dataset_sha256","synthetic","case"}
    if not required.issubset(rows.columns) or rows.empty or not rows["synthetic"].eq(True).all():
        raise ValueError("Invalid synthetic audit records.")
    if rows["case"].nunique()!=1 or rows["dataset_sha256"].nunique()!=1:
        raise ValueError("Do not mix scenarios or datasets.")
    if not 1 <= k <= rows["pool_size"].min() or threshold <= 0 or bootstrap < 100:
        raise ValueError("Invalid cutoff, threshold or bootstrap count.")
    if not rows["rank"].between(1, rows["pool_size"]).all():
        raise ValueError("Rank outside candidate pool.")
    if set(rows["period"])!={"Baseline","Current"} or set(rows["group"])!=set(GROUPS):
        raise ValueError("Missing periods or variants.")
    keys=["context","replicate"]
    wide=rows.pivot(index=keys,columns=["period","group"],values="rank")
    if wide.isna().any().any():
        raise ValueError("Incomplete matched observations.")
    # Require each context to contain the same replicate IDs.
    replicate_sets=rows.groupby("context")["replicate"].agg(lambda x: tuple(sorted(set(x))))
    if replicate_sets.nunique()!=1:
        raise ValueError("Unequal replicate coverage.")
    b=wide[("Baseline","Rural")]-wide[("Baseline","Urban")]
    c=wide[("Current","Rural")]-wide[("Current","Urban")]
    paired=pd.DataFrame({"baseline_gap":b,"current_gap":c,"gap_change":c-b,
        "abs_movement":(abs(wide[("Current","Urban")]-wide[("Baseline","Urban")])+abs(wide[("Current","Rural")]-wide[("Baseline","Rural")]))/2})
    per_context=paired.groupby(level="context").mean()
    n=len(per_context)
    rng=np.random.default_rng(seed)
    def ci(series):
        x=np.asarray(series,dtype=float)
        if len(x)<MIN_CONTEXTS: return [None,None]
        means=x[rng.integers(0,len(x),size=(bootstrap,len(x)))].mean(axis=1)
        return [float(v) for v in np.quantile(means,[.025,.975])]
    def flag(value, interval):
        if n<MIN_CONTEXTS: return "Insufficient evidence"
        if abs(value)>=threshold and (interval[0]>0 or interval[1]<0):
            return "Investigate"
        return "No threshold alert"
    dc=float(per_context.gap_change.mean())
    dci=ci(per_context.gap_change)
    cg=float(per_context.current_gap.mean())
    cci=ci(per_context.current_gap)
    base=float(per_context.baseline_gap.mean())
    x=rows.copy()
    x["selected"]=(x["rank"]<=k).astype(float)
    x["exposure"]=np.where(x["rank"]<=k, 1/np.log2(x["rank"]+1),0)
    metrics=x.groupby(["period","group"],sort=False).agg(selection_rate=("selected","mean"),
        mean_exposure=("exposure","mean"),mean_rank=("rank","mean"),observations=("rank","size")).reset_index()
    m=float(per_context.abs_movement.mean())
    result={"synthetic":True,"case":str(rows["case"].iloc[0]),"contexts":n,"queries":len(rows),
          "k":k,"rank_threshold":threshold,"baseline_gap":base,"current_gap":cg,
          "current_gap_ci":cci,"gap_change":dc,"gap_change_ci":dci,
          "mean_absolute_rank_movement":m,"disparity_status":flag(cg,cci),
          "change_status":flag(dc,dci),"movement_status":"Review context" if n>=MIN_CONTEXTS and m>=threshold else ("Insufficient evidence" if n<MIN_CONTEXTS else "No threshold alert"),
          "group_metrics":metrics.to_dict("records"),"dataset_sha256":str(rows["dataset_sha256"].iloc[0])}
    return result, per_context.reset_index()
