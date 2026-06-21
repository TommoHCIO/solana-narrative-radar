#!/usr/bin/env python
"""Solana Narrative Radar: lightweight agent-built narrative detector.

The tool uses public GitHub Search API signals to detect emerging Solana
builder narratives and turns them into concrete product ideas. It is intentionally
zero-dependency so another agent/reviewer can reproduce it quickly.
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import math
import os
import sys
import time
import urllib.parse
import urllib.request
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any

GITHUB_API = "https://api.github.com/search/repositories"
UA = "solana-narrative-radar/0.1 (+https://github.com/TommoHCIO/solana-narrative-radar)"

NARRATIVES = [
    {
        "name": "Agent wallets and autonomous Solana ops",
        "queries": [
            'solana ai agent pushed:>={since}',
            'solana autonomous agent pushed:>={since}',
            'solana wallet agent pushed:>={since}',
        ],
        "why": "AI agents need transaction signing, risk limits, and onchain memory before they can operate safely on Solana.",
        "ideas": [
            "Policy wallet SDK: spending limits, allowlisted programs, and human override for Solana agents.",
            "Agent activity explorer that labels agent-owned wallets, actions, failed transactions, and cost per task.",
            "Simulation-first agent executor that runs every proposed transaction through local/account-state checks before signing.",
        ],
    },
    {
        "name": "Payments, subscriptions, and stablecoin checkout",
        "queries": [
            'solana payments subscription pushed:>={since}',
            'solana usdc checkout pushed:>={since}',
            'solana allowances pushed:>={since}',
        ],
        "why": "Stablecoin UX is shifting from one-off transfers toward merchant checkout, recurring billing, and delegated allowances.",
        "ideas": [
            "USDC subscription primitive with revocable allowance accounts and merchant webhooks.",
            "Checkout analytics dashboard that reconciles Solana Pay transactions to invoices and refunds.",
            "No-code payment link generator for small merchants with SPL token settlement and CSV exports.",
        ],
    },
    {
        "name": "Compressed consumer apps and state at scale",
        "queries": [
            'solana compressed nft pushed:>={since}',
            'solana state compression pushed:>={since}',
            'solana bubblegum pushed:>={since}',
        ],
        "why": "Compression keeps reappearing where apps need cheap state: loyalty, credentials, gaming inventory, and mass NFT distribution.",
        "ideas": [
            "Compressed loyalty pass toolkit for cafes/events with claim links and anti-sybil heuristics.",
            "Game inventory indexer for compressed NFTs with wallet-level item history and rarity diffs.",
            "Credential issuer that mints compressed attestations and exposes a verification API.",
        ],
    },
    {
        "name": "Blinks, actions, and transaction UX distribution",
        "queries": [
            'solana blinks actions pushed:>={since}',
            'solana actions api pushed:>={since}',
            'solana transaction link pushed:>={since}',
        ],
        "why": "Actions and Blinks turn Solana transactions into shareable internet objects, moving UX from dApps into feeds and chats.",
        "ideas": [
            "Blink QA crawler that validates metadata, simulation success, icon sizes, and wallet compatibility.",
            "A/B testing layer for Solana Actions measuring conversion from view to signed transaction.",
            "Compliance-safe action templates for donations, event tickets, and creator memberships.",
        ],
    },
    {
        "name": "DePIN and sensor-verifiable networks",
        "queries": [
            'solana depin pushed:>={since}',
            'solana sensor network pushed:>={since}',
            'solana iot rewards pushed:>={since}',
        ],
        "why": "DePIN teams need transparent reward accounting, device proofs, and fraud monitoring, all areas where Solana is a natural settlement layer.",
        "ideas": [
            "DePIN reward anomaly monitor that flags impossible device movement and suspicious earnings clusters.",
            "Proof dashboard combining device uptime, location attestations, and Solana reward payouts.",
            "Open simulator for DePIN token emissions under device growth and fraud assumptions.",
        ],
    },
]


@dataclass
class RepoSignal:
    name: str
    url: str
    stars: int
    pushed_at: str
    description: str
    query: str


def get_json(url: str, token: str | None = None) -> dict[str, Any]:
    headers = {"User-Agent": UA, "Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def search_repos(query: str, token: str | None, limit: int = 5) -> list[RepoSignal]:
    params = urllib.parse.urlencode({"q": query, "sort": "updated", "order": "desc", "per_page": limit})
    data = get_json(f"{GITHUB_API}?{params}", token=token)
    repos = []
    for item in data.get("items", [])[:limit]:
        repos.append(
            RepoSignal(
                name=item.get("full_name", ""),
                url=item.get("html_url", ""),
                stars=int(item.get("stargazers_count") or 0),
                pushed_at=item.get("pushed_at", ""),
                description=item.get("description") or "",
                query=query,
            )
        )
    return repos


def score(signals: list[RepoSignal]) -> float:
    # Blend breadth, freshness proxy, and star gravity without letting old large repos dominate.
    return round(len(signals) * 10 + sum(math.log10(s.stars + 1) for s in signals) * 8, 2)


def analyze(days: int = 14, token: str | None = None) -> dict[str, Any]:
    since = (dt.datetime.utcnow() - dt.timedelta(days=days)).date().isoformat()
    results = []
    for narrative in NARRATIVES:
        signals: list[RepoSignal] = []
        for q in narrative["queries"]:
            query = q.format(since=since)
            try:
                signals.extend(search_repos(query, token=token, limit=4))
                time.sleep(0.8)  # stay friendly to unauthenticated GitHub limits
            except Exception as exc:  # keep partial output useful
                signals.append(RepoSignal("ERROR", "", 0, "", f"{type(exc).__name__}: {exc}", query))
        # de-duplicate by URL
        dedup = {s.url or (s.name + s.query): s for s in signals}
        clean = list(dedup.values())
        results.append({
            "name": narrative["name"],
            "why": narrative["why"],
            "score": score([s for s in clean if s.name != "ERROR"]),
            "signals": [asdict(s) for s in clean[:10]],
            "ideas": narrative["ideas"],
        })
    results.sort(key=lambda x: x["score"], reverse=True)
    return {"generated_at": dt.datetime.utcnow().replace(microsecond=0).isoformat() + "Z", "window_days": days, "narratives": results}


def to_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Solana Narrative Radar Report",
        "",
        f"Generated: `{report['generated_at']}`",
        f"Signal window: last `{report['window_days']}` days of public GitHub repository updates/search results.",
        "",
        "This is not a market report. It is an agent-readable builder signal scan: public developer activity is clustered into narratives, scored, and translated into concrete product ideas.",
        "",
    ]
    for i, n in enumerate(report["narratives"], 1):
        lines += [f"## {i}. {n['name']} — score {n['score']}", "", n["why"], "", "### Example signals"]
        for s in n["signals"][:5]:
            desc = (s["description"] or "No description").replace("\n", " ")
            lines.append(f"- [{s['name']}]({s['url']}) — ⭐ {s['stars']} — pushed `{s['pushed_at']}` — {desc}")
        lines += ["", "### Build ideas"]
        for idea in n["ideas"]:
            lines.append(f"- {idea}")
        lines.append("")
    return "\n".join(lines)


def to_html(markdown: str) -> str:
    # Tiny markdown-ish renderer for the generated report.
    body = []
    for line in markdown.splitlines():
        if line.startswith("# "):
            body.append(f"<h1>{html.escape(line[2:])}</h1>")
        elif line.startswith("## "):
            body.append(f"<h2>{html.escape(line[3:])}</h2>")
        elif line.startswith("### "):
            body.append(f"<h3>{html.escape(line[4:])}</h3>")
        elif line.startswith("- "):
            body.append(f"<li>{html.escape(line[2:])}</li>")
        elif line.strip():
            body.append(f"<p>{html.escape(line)}</p>")
        else:
            body.append("")
    return """<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Solana Narrative Radar</title><style>body{font-family:Inter,system-ui,sans-serif;max-width:980px;margin:40px auto;padding:0 20px;line-height:1.55;background:#080a12;color:#f4f7fb}a{color:#7dd3fc}h1,h2{line-height:1.1}h2{margin-top:42px;color:#a7f3d0}h3{color:#fde68a}li{margin:8px 0;padding-left:4px}p{color:#cbd5e1}code{background:#111827;padding:2px 5px;border-radius:4px}</style></head><body>""" + "\n".join(body) + "</body></html>"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=14)
    ap.add_argument("--out", default="out")
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    report = analyze(days=args.days, token=os.getenv("GITHUB_TOKEN"))
    (out / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    md = to_markdown(report)
    (out / "REPORT.md").write_text(md, encoding="utf-8")
    (out / "index.html").write_text(to_html(md), encoding="utf-8")
    print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
