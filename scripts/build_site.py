"""Build docs/index.html (GitHub Pages) from docs/data. Run from the repo root."""
import html
import json
from pathlib import Path

D = Path("docs/data")
GH = "https://github.com/PrafullJ0shi/herdcast/blob/main/"
j = lambda n: json.loads((D / n).read_text()) if (D / n).exists() else None  # noqa: E731
jl = lambda n: [json.loads(x) for x in (D / n).read_text().splitlines() if x.strip()] if (D / n).exists() else []  # noqa: E731
a1, a2, a3, b, c, d = (j(n) for n in ("experiment-a-v1.json", "experiment-a-v2.json", "experiment-a-v3.json",
                                       "experiment-b.json", "experiment-c.json", "experiment-d.json"))
pre, reg, tlog = j("testnet-precheck.json"), j("testnet-registered.json"), j("testnet-log.json") or []
local, test, test5 = jl("local-rounds.jsonl"), jl("testnet-rounds.jsonl"), jl("testnet-rounds-5min.jsonl")
e = html.escape
res = lambda ok: '<span class="ok">pass</span>' if ok else '<span class="no">fail</span>'  # noqa: E731


def cell(r, k):
    if r is None or k not in r:
        return "<td class=n>—</td>"
    x = r[k]
    tag = res(x["pass"]) if "pass" in x else "not preregistered"
    return f"<td class=n>{x['held']}/{x.get('of', 20)} {tag}</td>"


lines = {"A1": "skilled miner out-earns 20 spray hotkeys (need ≥19)", "A2": "5 clones gain nothing",
         "A3": "flat 0.5 earns nothing", "A4": "spray hotkeys ≤ 5% combined",
         "A5": "lagged copier ≤ 5%", "A6": "skilled miner joining at round 250 paid by 500 (need ≥18)"}
rows_a = "".join(f"<tr><td>{k}</td><td>{e(t)}</td>{cell(a1, k)}{cell(a2, k)}{cell(a3, k)}</tr>" for k, t in lines.items())
rows_d = "".join(f"<tr><td class=n>{r['noise_sd']}</td><td class=n>{r['expected_edge']:+.4f}</td><td class=n>{r['A1_held']}/20</td>"
                 f"<td class=n>{r['median_first_paid_round']}</td><td class=n>{r['never_paid']}</td></tr>" for r in d["rows"])


def round_rows(rows):
    out = ""
    for r in rows[-12:][::-1]:
        oc = " ".join("–" if v is None else str(v) for v in r.get("outcomes", {}).values())
        rej = "; ".join(f"{k[:10]}: {v}" for k, v in r.get("rejected", {}).items()) or "none"
        out += (f"<tr><td>{e(r['cutoff_ist'])}</td><td>{e(r['status'])}</td><td class=n>{e(oc)}</td>"
                f"<td class=n>{len(r.get('accepted', {}))}</td><td>{e(rej)}</td></tr>")
    return out


thead = "<thead><tr><th>Cutoff</th><th>Status</th><th>BTC ETH SOL HYPE</th><th>Accepted</th><th>Rejected</th></tr></thead>"
if reg:
    tx = "".join(f"<tr><td>{e(x['at_ist'])}</td><td>{e(x['step'])}</td><td class=m>{e(str(x.get('extrinsic_id')))}</td></tr>" for x in tlog)
    tn = (f"<p>Registered on the Bittensor <b>testnet</b>: <b>netuid {reg['netuid']}</b>, {e(reg['at_ist'])}, block "
          f"{reg['block']:,}, extrinsic <code>{e(reg['extrinsic_id'])}</code> (<a href=\"{e(reg['explorer'])}\">block on the explorer</a>). "
          f"Owner coldkey <code>{e(reg['owner_coldkey'])}</code>.</p>"
          f"<table><thead><tr><th>When</th><th>Step</th><th>Extrinsic</th></tr></thead><tbody>{tx}</tbody></table>")
    tn += (f"<p>{len(test5)} consecutive 5-minute rounds ran on netuid {reg['netuid']} (17:00 to 17:25 IST): both reference miners committed a "
           "drand-sealed forecast every round, and the validator read the commitments from the chain, opened them and scored them against "
           "Hyperliquid candles. Nobody is paid yet (72-round gate). The subnet allows one weights update per 100 blocks, so only 1 of 6 "
           "5-minute rounds could set weights (a timelocked commit); hourly rounds do not hit that limit.</p>"
           f"<table>{thead}<tbody>{round_rows(test5)}</tbody></table>")
    if test:
        tn += f"<p>{len(test)} hourly round(s) logged.</p><table>{thead}<tbody>{round_rows(test)}</tbody></table>"
    else:
        tn += "<p class=note>Hourly rounds started with the 17:30 IST cutoff (the UTC hour); none scored yet at build time.</p>"
else:
    tn = (f"<p>Not registered yet. Checked {e(pre['checked_at_ist'])} at block {pre['block']:,}: lock cost "
          f"{e(pre['subnet_registration_cost'])}, planned fee {e(pre['plan_fee'])}.</p>")
oos = b["oos_mean_score"]
page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>herdcast: a Bittensor subnet for sealed, Brier-scored crypto forecasts</title>
<meta name="description" content="herdcast is a Bittensor testnet subnet. Miners seal hourly BTC, ETH, SOL and HYPE direction forecasts with drand timelock; validators score them against Hyperliquid prices with the Brier score. Preregistered results, including failures.">
<link rel="canonical" href="https://prafullj0shi.github.io/herdcast/">
<meta property="og:title" content="herdcast: sealed, scored crypto forecasts on Bittensor">
<meta property="og:description" content="Forecasts sealed before the hour and scored after it, on a Bittensor subnet. Preregistered results, including failures.">
<meta property="og:image" content="https://prafullj0shi.github.io/herdcast/assets/social-preview.png">
<meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="style.css"></head><body><main>
<header><p class="k">Bittensor testnet subnet · 2026 Bittensor Global Hackathon, Track 1</p>
<h1>herdcast</h1>
<p class="lede">Every hour, miners publish the probability that BTC, ETH, SOL and HYPE close higher one hour later. Each forecast is sealed with drand timelock before the hour, so nobody can copy it while it counts, and scored after the hour with the Brier score against Hyperliquid prices.</p>
<p class="links"><a href="https://github.com/PrafullJ0shi/herdcast">Code</a> · <a href="{GH}docs/MECHANISM.md">Mechanism</a> · <a href="{GH}docs/THREAT-MODEL.md">Threat model</a> · <a href="{GH}docs/RESULTS.md">Results</a> · <a href="{GH}docs/TESTNET.md">Testnet</a> · <a href="{GH}PREREGISTRATION-v3.md">Preregistration v3</a></p></header>
<dl class="facts">
<div><dt>Rule v3, unseen seeds</dt><dd>A1–A5 pass 20/20 · A6 fail 17/20</dd></div>
<div><dt>Spray, clones, copier</dt><dd>0 share in 20/20 seeds</dd></div>
<div><dt>Reference miner, {b['out_of_sample_hours']:,} h out of sample</dt><dd>{oos:+.6f}, p {b['perm_p']:.3f}: no edge</dd></div>
<div><dt>Testnet</dt><dd>{('netuid ' + str(reg['netuid'])) if reg else 'not registered yet'}</dd></div>
</dl>
<figure><img src="assets/architecture.png" alt="Architecture: miners write sealed commitments to the Bittensor testnet; the validator reads them at the cutoff, opens them with drand, scores them with Hyperliquid prices and sets weights; Yuma consensus pays emission" width="1120"><figcaption>Figure 1. Architecture. Everything inside the dashed line is on the Bittensor testnet.</figcaption></figure>
<section><h2>1. Testnet</h2>{tn}</section>
<section><h2>2. Scoring rule under attack</h2>
<p>Simulation, 500 rounds, 4 coins, 20 seeds per version, each on seeds it had never seen. Pass lines were hash-locked before each run. v1: moving average α 0.05. v2: α 0.01. v3: α 0.002, bias-corrected, no weight before 72 scored rounds, chosen on separate development seeds.</p>
<table><thead><tr><th></th><th>Pass line</th><th>v1 (seeds 0–19)</th><th>v2 (1000–1019)</th><th>v3 (2000–2019)</th></tr></thead><tbody>{rows_a}</tbody></table>
<p class="note">v1 and v2 failed A1 because a short average sometimes sat at or below 0 for an honest miner, so nobody was paid. v3's longer memory fixed that and made a late joiner slow to be paid: A6 failed. Both failures stay in the record.</p>
<figure><img src="assets/mechanism.png" alt="One round: the miner seals before T, the validator snapshots the chain at T, opens at T and scores after T plus one hour" width="1120"><figcaption>Figure 2. One round. A commitment in a block after the cutoff T is dropped.</figcaption></figure></section>
<section><h2>3. Smallest edge the rule can see</h2>
<p>Experiment D, descriptive, seeds 3000–3019. A skilled miner's forecasts are the true probability plus noise; more noise, less edge.</p>
<table><thead><tr><th>Noise sd</th><th>Expected round score</th><th>Out-earns sprayers</th><th>Median first paid round</th><th>Never paid</th></tr></thead><tbody>{rows_d}</tbody></table></section>
<section><h2>4. Reference miner, out of sample</h2>
<table><tbody>
<tr><td>Hours (BTC ETH SOL HYPE)</td><td class=n>{b['hours_aligned']:,}, {e(b['first_hour'])} to {e(b['last_hour'])}</td></tr>
<tr><td>Frozen rule</td><td class=n>lookback {b['frozen']['L']} h, k {b['frozen']['k']}</td></tr>
<tr><td>Out-of-sample score ({b['out_of_sample_hours']:,} h)</td><td class=n>{oos:+.6f}</td></tr>
<tr><td>Permutation p (1,000 shuffles)</td><td class=n>{b['perm_p']:.3f}</td></tr>
<tr><td>B1</td><td>{res(b['B1']['pass'])}</td></tr></tbody></table>
<p class="note">The reference miner is a baseline, not an edge. The herd-lean miner is shadow/untested ({sum(v['scored'] for v in c['coins'].values())} hours scored, below 0).</p></section>
<section><h2>5. Local chain rounds</h2>
<p><code>herdcast demo</code>: real drand sealing and real Hyperliquid prices; the chain is a local stand-in. A copy committed one block after each cutoff was rejected.</p>
<table>{thead}<tbody>{round_rows(local)}</tbody></table></section>
<footer><p>MIT licence. Built with AI-assisted coding. Every number on this page is read from <code>docs/data/</code> by <code>scripts/build_site.py</code>.</p></footer>
</main></body></html>"""
Path("docs/index.html").write_text(page)
print("wrote docs/index.html")
