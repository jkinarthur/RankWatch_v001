import pytest
import pandas as pd
from fastapi.testclient import TestClient
from mock_vendor.api import app
from auditkit.dataset import generate
from auditkit.client import RankingClient
from auditkit.engine import run, summarize, fingerprint, SCENARIOS

@pytest.fixture(scope="module")
def experiments():
    dataset=generate(contexts=24)
    with TestClient(app) as http:
        client=RankingClient(http)
        return {case:run(client,dataset,case,repeats=2) for case in SCENARIOS}

def test_reproducible_dataset():
    assert generate()==generate()
    assert fingerprint(generate())!=fingerprint(generate(seed=1))

def test_identical_qualifications(experiments):
    stable=experiments["stable"]
    assert len(stable)==24*2*2*2
    s,_=summarize(stable)
    assert s["current_gap"]==0
    assert s["gap_change"]==0
    assert s["change_status"]=="No threshold alert"

def test_persistent_disparity(experiments):
    s,_=summarize(experiments["persistent disparity"])
    assert s["disparity_status"]=="Investigate"
    assert s["change_status"]=="No threshold alert"

def test_new_disparity(experiments):
    s,_=summarize(experiments["new disparity"])
    assert s["change_status"]=="Investigate"
    assert s["gap_change_ci"][0]>0
    g=pd.DataFrame(s["group_metrics"]).query("period == 'Current'").set_index("group")
    assert g.loc["Urban","mean_exposure"]>g.loc["Rural","mean_exposure"]

def test_noise(experiments):
    s,_=summarize(experiments["random variation"])
    assert s["change_status"]=="No threshold alert"
    assert s["mean_absolute_rank_movement"]>0

def test_policy_change(experiments):
    s,_=summarize(experiments["policy change"])
    assert s["change_status"]=="No threshold alert"
    assert s["movement_status"]=="Review context"

def test_small_sample(experiments):
    rows=experiments["new disparity"].query("context == 'context-000'")
    s,_=summarize(rows)
    assert s["change_status"]=="Insufficient evidence"
    assert s["gap_change_ci"]==[None,None]

def test_incomplete_pairs(experiments):
    with pytest.raises(ValueError,match="Incomplete"):
        summarize(experiments["stable"].iloc[1:])

def test_cutoff(experiments):
    with pytest.raises(ValueError):
        summarize(experiments["stable"],k=21)

def test_reject_duplicate_ids():
    c=generate(contexts=1)["contexts"][0]["focal"]
    with TestClient(app) as http:
        assert http.post("/rank",json={"candidates":[c,c],"replicate":0}).status_code==422

def test_adapter_rejects_incomplete():
    class Fake:
        def post(self,*args,**kwargs): return self
        def raise_for_status(self): pass
        def json(self): return {"synthetic":True,"ranking":[]}
    with pytest.raises(ValueError):
        RankingClient(Fake()).rank([{"id":"x"}],"stable",0)

def test_api_returns_only_rank():
    c=generate(contexts=1)["contexts"][0]
    with TestClient(app) as http:
        result=http.post("/rank",json={"candidates":[c["focal"],*c["pool"]],"replicate":0}).json()
    assert set(result)=={"synthetic","ranking"}
    assert len(result["ranking"])==20
