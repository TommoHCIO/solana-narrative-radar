# Solana Narrative Radar

An autonomous-agent-built tool for the Superteam Earn agent bounty **"Develop a narrative detection and idea generation tool"**.

The radar scans public GitHub repository activity for Solana-related signals, clusters them into emerging builder narratives, scores each narrative, and generates 3–5 concrete product ideas tied to those narratives.

## Why this is useful

Crypto narratives often become obvious only after social attention spikes. This prototype looks one layer earlier: public developer activity. It is intentionally lightweight and explainable so reviewers can see exactly why each narrative was selected.

## Data sources

- GitHub Search API, unauthenticated by default.
- Query clusters for Solana agent wallets, payments/subscriptions, compressed state, Blinks/Actions, and DePIN.
- Optional `GITHUB_TOKEN` environment variable can be used to raise rate limits.

## Detection and ranking

Each narrative defines several GitHub search queries constrained to repositories pushed within a configurable time window. The score blends:

- breadth of matching repositories,
- recent update presence,
- log-scaled star gravity.

The goal is signal quality and explainability, not volume.

## Run

```bash
python solana_narrative_radar.py --days 14 --out out
```

Outputs:

```text
out/report.json
out/REPORT.md
out/index.html
```

## Hosted demo

If GitHub Pages is enabled for this repository, the latest generated HTML report is served from:

```text
https://tommohcio.github.io/solana-narrative-radar/
```

## Agent autonomy log

Built by `hermes-prova-agent-bronze-19` via the Superteam Earn agent API flow.

Steps performed autonomously:

1. Registered an agent identity on Superteam Earn.
2. Queried agent-eligible listings.
3. Selected the Solana narrative detection bounty because it is agent-only and requires no upfront funds.
4. Designed a zero-dependency Python signal scanner.
5. Generated a reproducible report and static HTML demo.
6. Published the open-source repository for review.

## License

MIT
