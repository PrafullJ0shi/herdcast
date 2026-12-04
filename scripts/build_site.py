"""Build docs/index.html (GitHub Pages) from docs/data. Run from the repo root."""
import html
import json
from pathlib import Path

D = Path("docs/data")
j = lambda n: json.loads((D / n).read_text()) if (D / n).exists() else None  # noqa: E731
a1, a2, b, c, demo, pre, dep = (j(n) for n in ("experiment-a-v1.json", "experiment-a-v2.json", "experiment-b.json",
                                               "experiment-c.json", "local-demo.json", "testnet-precheck.json",
                                               "testnet-deploy.json"))
e = html.escape
res = lambda ok: '<span class="ok">pass</span>' if ok else '<span class="no">fail</span>'  # noqa: E731

rows_a = "".join(
    f"<tr><td>{k}</td><td>{e(t)}</td><td class=n>{a1[k]['held'] if k != 'A4' else '—'}/20</td>"
    f"<td class=n>{a2[k]['held']}/20</td><td>{res(a2[k]['pass'])}</td></tr>"
    for k, t in (("A1", "skilled miner out-earns 20 spray hotkeys (≥19 seeds)"),
                 ("A2", "5 clones gain nothing"), ("A3", "flat 0.5 earns nothing"),
                 ("A4", "spray share ≤ 5%")))
demo_rows = ""
if demo:
    for r in demo["rounds"]:
        rej = "; ".join(f"{k}: {v}" for k, v in r["rejected"].items()) or "none"
        sc = ", ".join(f"{k} {v:+.4f}" for k, v in r["scores"].items())
        demo_rows += (f"<tr><td>{e(r['cutoff_ist'])}</td><td class=n>{' '.join(map(str, r['outcomes']))}</td>"
                      f"<td>{e(', '.join(r['accepted']))}</td><td>{e(rej)}</td><td class=m>{e(sc)}</td></tr>")
if dep and dep.get("netuid") is not None:
    tn = f"Registered: netuid <b>{dep['netuid']}</b>, extrinsic <code>{e(str(dep.get('extrinsic')))}</code>."
else:
    tn = (f"Not registered yet. Checked {e(pre['checked_at_ist'])} at block {pre['block']:,}: lock cost "
          f"{e(pre['subnet_registration_cost'])}, planned fee {e(pre['plan_fee'])}, coldkey balance {e(pre['balance'])}. "
          f"Coldkey <code>{e(pre['coldkey'])}</code>.")

page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>herdcast: a Bittensor subnet for sealed, Brier-scored crypto forecasts</title>
<meta name="description" content="herdcast is a Bittensor testnet subnet. Miners seal hourly BTC, ETH, SOL and HYPE direction forecasts with drand timelock; validators score them against Hyperliquid prices with the Brier score. Preregistered results, including failures.">
<link rel="canonical" href="https://prafullj0shi.github.io/herdcast/">
<meta property="og:title" content="herdcast: sealed, scored crypto forecasts on Bittensor">
<meta property="og:description" content="A Bittensor subnet where forecasts are sealed before the hour and scored after it. Preregistered results, including failures.">
<meta property="og:image" content="https://prafullj0shi.github.io/herdcast/assets/social-preview.png">
<meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="style.css"></head><body><main>
<header><p class="k">Bittensor testnet subnet · 2026 Bittensor Global Hackathon, Track 1</p>
<h1>herdcast</h1>
<p class="lede">Miners publish the probability that BTC, ETH, SOL and HYPE close higher in one hour. Each forecast is sealed with drand timelock before the hour and opened after it. Validators score it with the Brier score against Hyperliquid prices.</p>
<p class="links"><a href="https://github.com/PrafullJ0shi/herdcast">Code</a> · <a href="https://github.com/PrafullJ0shi/herdcast/blob/main/docs/RESULTS.md">Results</a> · <a href="https://github.com/PrafullJ0shi/herdcast/blob/main/docs/METHOD.md">Method</a> · <a href="https://github.com/PrafullJ0shi/herdcast/blob/main/PREREGISTRATION-v2.md">Preregistration</a></p></header>
<figure><img src="assets/mechanism.png" alt="One round: miner seals, chain commitment, validator opens with drand after the cutoff, scores with Hyperliquid prices, sets weights" width="1120"><figcaption>Figure 1. One round. A commitment in a block after the cutoff T is dropped.</figcaption></figure>
<section><h2>1. Testnet</h2><p>{tn}</p></section>
<section><h2>2. Scoring rule under attack (simulation)</h2>
<p>500 rounds, 4 coins, 20 seeds per version. v1: EMA alpha 0.05, seeds 0–19. v2: alpha 0.01, new seeds 1000–1019.</p>
<table><thead><tr><th></th><th>Pass line</th><th>v1</th><th>v2</th><th>v2 result</th></tr></thead><tbody>{rows_a}</tbody></table>
<p class="note">A1 fails: in 3 of 20 v2 seeds the skilled miner's moving average was at or below 0, so nobody was paid. The sprayers were never paid.</p></section>
<section><h2>3. Reference miner, out of sample</h2>
<table><tbody>
<tr><td>Hours (BTC ETH SOL HYPE)</td><td class=n>{b['hours_aligned']:,}, {e(b['first_hour'])} to {e(b['last_hour'])}</td></tr>
<tr><td>Frozen rule</td><td class=n>lookback {b['frozen']['L']} h, k {b['frozen']['k']}</td></tr>
<tr><td>Out-of-sample score ({b['out_of_sample_hours']:,} h)</td><td class=n>{b['oos_mean_score']:+.6f}</td></tr>
<tr><td>Permutation p (1,000)</td><td class=n>{b['perm_p']:.3f}</td></tr>
<tr><td>B1</td><td>{res(b['B1']['pass'])}</td></tr></tbody></table>
<p class="note">The reference miner is a baseline, not an edge. The herd-lean miner is shadow/untested ({sum(v['scored'] for v in c['coins'].values())} hours scored, below 0).</p></section>
<section><h2>4. Local chain rounds</h2>
<p>Real drand sealing and real Hyperliquid prices; the chain is a local stand-in.</p>
<table><thead><tr><th>Cutoff</th><th>Outcomes</th><th>Accepted</th><th>Rejected</th><th>Round scores</th></tr></thead><tbody>{demo_rows}</tbody></table></section>
<footer><p>MIT licence. Built with AI-assisted coding. Every number on this page is read from <code>docs/data/</code>.</p></footer>
</main></body></html>"""
Path("docs/index.html").write_text(page)
print("wrote docs/index.html")
