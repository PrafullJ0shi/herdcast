# DEVELOPMENT ONLY: seeds 100-299, never used for any evaluation. Chooses the v3 setting.
import random, sys, json
from herdcast.scoring import Ledger, score_round
def run(seed, alpha, bc, gate, rounds=500):
    rng=random.Random(seed); hks=["skilled","flat"]+[f"spray-{i}" for i in range(20)]
    L=Ledger(alpha=alpha,bias_correct=bc,min_rounds=gate)
    for _ in range(rounds):
        q=[rng.uniform(.35,.65) for _ in range(4)]; y=[1 if rng.random()<x else 0 for x in q]
        f={"skilled":tuple(x+rng.gauss(0,.05) for x in q),"flat":(.5,)*4}
        for i in range(20): f[f"spray-{i}"]=tuple(rng.uniform(.02,.98) for _ in range(4))
        L.update(score_round(f,y,hks))
    w=L.weights(hks); return w["skilled"]>sum(w[f"spray-{i}"] for i in range(20))
res={}
for a in (0.01,0.005,0.002,0.001):
    for bc in (False,True):
        k=sum(run(s,a,bc,72) for s in range(100,300)); res[f"{a}-{bc}"]=k; print(a,bc,k,"/200",flush=True)
json.dump(res,open("docs/data/dev-explore-v3.json","w"))
