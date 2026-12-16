"""Reproduce all scenarios through the local HTTP service."""
import argparse
import json
from pathlib import Path
from .dataset import generate
from .client import RankingClient, connect
from .engine import SCENARIOS, run, summarize

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--output", default="results")
    p.add_argument("--contexts", type=int, default=40)
    p.add_argument("--repeats",type=int,default=3)
    a=p.parse_args()
    out=Path(a.output); out.mkdir(parents=True,exist_ok=True)
    dataset=generate(contexts=a.contexts)
    summaries=[]
    with connect() as http:
        client=RankingClient(http)
        for case in SCENARIOS:
            rows=run(client,dataset,case,a.repeats)
            s,_=summarize(rows)
            rows.to_csv(out/(case.replace(" ","_")+".csv"),index=False)
            summaries.append(s)
            print(case, "gap:",round(s["current_gap"],3),"change:",round(s["gap_change"],3),s["change_status"])
    (out/"summary.json").write_text(json.dumps(summaries,indent=2)+"\n")
if __name__=="__main__": main()
