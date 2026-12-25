#!/usr/bin/env python3
"""
Build the claims register from the page's own data-gt-id attributes.

The homepage and its linked archive cite evidence IDs in data-gt-id
attributes. This script reads those attributes back out,
joins them to the evidence status table below, and writes
static/claims-register.csv.

Generating the register from the page rather than maintaining it by hand
is the whole point: a hand-kept register drifts the moment someone edits
a section, and a register that disagrees with the page is worse than no
register. If a claim moves, the row moves with it.

Statuses follow GROUND_TRUTH.md:

  DOC      backed by something a third party can open: a public repo, a
           DOI, a certification, or the 2021 resume.
  STATED   the owner's own account of their work. Usable, and honest to
           label as such, but not independently checkable.
  VERIFY   unresolved conflict or missing value. MUST NOT be published.
  BLOCKED  does not ship until the stated problem is fixed.

Usage
-----
    python scripts/build-claims-register.py            # write the CSV
    python scripts/build-claims-register.py --check    # CI: verify in sync
"""
from __future__ import annotations

import argparse
import csv
import io
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
INDEX_HTML = REPO_ROOT / "index.html"
ARCHIVE_HTML = REPO_ROOT / "previous.html"
REGISTER_CSV = REPO_ROOT / "static" / "claims-register.csv"

# id -> (claim, status, how a reader checks it)
#
# The four project ids marked DOC were read directly from their public
# repositories on 2026-08-15; the "evidence" column names the file or
# artifact that settles each one. AutoApply is STATED precisely because
# it is private: no amount of confidence makes a closed repo checkable.
EVIDENCE: dict[str, tuple[str, str, str]] = {
    "E-PLAN": ("Teammates consult Naren about architecture, priorities, the product lifecycle, deployment planning and scheduling.", "STATED", "Owner account, December 22, 2026"),
    "P-TRACE": ("Read-only settlement workflow, 4 tools, 15 synthetic regression cases. Six false clears with totals only and zero with the browser policy on seven unsafe cases.", "DOC", "trace/engine.mjs, trace/eval.mjs, trace/EVAL.md and trace/engine.test.mjs"),
    "P-QWEN": ("Local Qwen2.5 7B constrained action selection on B-071. First prompt stopped early. Revised replay used 595 or 456 input tokens with identical payout finding.", "DOC", "trace/benchmark.mjs, trace/score_cpu.py, trace/first.json, trace/qwen.json and trace/reverse.json"),
    "E-REFRESH": ("Switched from full loads to replay-safe incremental merges. Refresh runtime fell from 30 minutes to under eight.", "STATED", "Owner-supplied résumé, December 22, 2026 and docs/exponenthr-work-item-stories.md, story 3"),
    "M-COST": ("Moving from fixed nodes to autoscaling at Missouri S&T saved $3,200 a month.", "STATED", "Owner-supplied résumé, December 22, 2026. Separate from ExponentHR costs."),
    "P-RELEASE": ("Synthetic ledger ignores matching replays, rejects conflicting versions and tests 10,000 IDs. Eight retrieval cases keep all required evidence at 89 tokens, seven at 88.", "DOC", "lab/release.mjs, lab/engine.mjs and lab/release.test.mjs"),
    "P-KV": ("Fixed two-layer example computes 8 new KV projections instead of 40 after a two-token append.", "DOC", "lab/inference.mjs and lab/inference.test.mjs"),
    # --- ExponentHR ---
    "E1-CDC": ('Compared source records, captured changes and job timestamps. Repaired the stale reports in under two days. Documented the shared marker separately.', 'STATED', 'Owner-supplied work record through December 22, 2026. Private employer evidence.'),
    "E2-CICD": ('Data Engineer from August 2024. Release owner for a warehouse serving hundreds of companies. Ran or coordinated 15 production releases including hotfixes across four environments in 2026.', 'STATED', 'Owner-supplied work record through December 22, 2026. Private employer evidence.'),
    "E-SCOPE": ('Three clients reported. A SQL check identified five more. IT and engineering brought all eight current within two days.', 'STATED', 'Owner-supplied work record through December 22, 2026. Private employer evidence.'),
    "E-HISTORY": ('Preserved descriptions by year. Compared 29 report references. Set-based joins took 1.4 seconds versus 66 on the test server with identical results. Released in November.', 'STATED', 'Owner-supplied work record through December 22, 2026. Private employer evidence.'),
    "E-VIEW": ('Projected up to 42 million rows at one client. SQL view matched 572,140 rows against two checks. Merged, awaiting release on December 22.', 'STATED', 'Owner-supplied work record through December 22, 2026. Private employer evidence.'),
    "E-MAINT": ('Checked 13 batches and led a three-phase recovery of 15 databases with IT. All reloaded in one day.', 'STATED', 'Owner-supplied work record through December 22, 2026. Private employer evidence.'),
    "E-IDEM": ('Rebuilt the copy tool for SQL Server availability groups. About 70 pipeline runs in 2026.', 'STATED', 'Owner-supplied work record through December 22, 2026. Private employer evidence.'),
    "E-OWN": ('Authored 132 of 186 merged code PRs across seven repositories, started the weekly sprint meeting and wrote 13 guides including the IT runbook.', 'STATED', 'Owner-supplied work record through December 22, 2026. Private employer evidence.'),
    "E3-FABRIC": ('Added primary keys to reporting tables to prepare for Microsoft Fabric mirroring.', 'STATED', 'Owner-supplied work record through December 22, 2026. Private employer evidence.'),
    "E-GENIE": ("Designing join and aggregation rules for nine business domains in Databricks AI/BI Genie", "STATED", "Owner account from November 2026. Work in progress."),
    # --- Missouri S&T ---
    "M1": ('Flagged a memory leak four hours before a projected outage', 'STATED', 'Current resume, Missouri S&T'),
    "M2": ('Filtered about 250 unnecessary alerts a week with per-service thresholds', 'STATED', 'Current resume, Missouri S&T'),
    "M3": ("Moved workloads from 20 fixed nodes to an autoscaling Azure Kubernetes Service cluster of 4 to 8 nodes", "STATED", "Employment record; no public artifact"),
    "M4": ("Co-authored study comparing VADER and RoBERTa sentiment analysis of museum reviews", "DOC", "DOI 10.1080/10495142.2025.2525123"),
    # --- C2FO ---
    "C-SQL": ("SQL-driven product and user-behavior analysis on a B2B fintech working-capital platform", "STATED", "Employment record; no public artifact"),
    "C-PRD": ("Wrote product requirements documents (PRDs) for the preferred-offers tool and reviewed the supplier withdrawal workflow with operations.", "STATED", "Owner work account"),
    "C-CSPO": ("Certified Scrum Product Owner", "DOC", "Scrum Alliance certification"),
    # --- Udaan ---
    "U-DATA-TOOLS": ("Operational data integration and reporting with SQL, Excel automation, Azure Synapse Analytics, SSIS and SSRS", "STATED", "Owner-confirmed; no public artifact"),
    "U-FORECAST": ("Prepared inventory reporting and used demand forecasts for sourcing.", "STATED", "Owner work account"),
    "U-FULFILL": ("Statistical demand analysis for capacity planning: 99.3% order fulfillment sustained", "STATED", "Employment record; no public artifact"),
    "U-RCA": ("Root-cause analysis on recurring value-chain failures with process flows rewritten", "DOC", "2021 resume"),
    "U-BCP": ("Business continuity plan devised and executed to keep delivery cycles running through application downtime", "DOC", "2021 resume"),
    # --- Zomato ---
    "Z-DATA-TOOLS": ("Data preparation and reporting using SQL, Python, Excel/VBA, Google BigQuery, SSIS, SSRS, Periscope, Redash and Tableau", "STATED", "Owner-confirmed; no public artifact"),
    "Z-COMP": ("Updated competitor reporting for pricing decisions.", "STATED", "Owner work account"),
    "Z-SEARCH": ("Contextual signals supplied and evaluated for search ranking (analyst side, not model training)", "STATED", "Employment record; scope deliberately narrowed on the page"),
    "Z-ES": ("Elasticsearch index over 100K+ internal documents: support desk volume down ~80%", "STATED", "Employment record; no public artifact"),
    "Z-CAMPAIGN": ("Funnel instrumentation and A/B tests on campaign and discount strategy: campaign revenue +200%", "STATED", "Employment record; no public artifact"),
    "Z-DASH": ("Central dashboard for category-level, city-wise launch percentage", "STATED", "Employment record; no public artifact"),
    "Z-PNL": ("Portfolio contribution from -18 to +2 rupees per order across 300 restaurants", "DOC", "2021 resume"),
    "Z-GROWTH": ("14% compounded growth in one quarter, campaign coverage lifted to 70%", "DOC", "2021 resume"),
    "Z-LOYALTY": ("200+ partners onboarded to a loyalty program, cutting discount burn 7% for that cohort", "DOC", "2021 resume"),
    "E-MCP": ("Integrated MCP with semantic definitions for employee self-service and onboarding.", "STATED", "Owner work record, December 2026"),
    "E-AICTX": ("Built an internal Claude Code context tool for table relationships, grain and SQL joins.", "STATED", "Owner work record, September 2026"),
    # --- Projects ---
    "P-RENEW": (
        "Three accepted events, one duplicate and one conflict. The synthetic Iceberg ledger showed $231 available after rollback and replay.",
        "DOC", "https://github.com/narendranathe/lakehouse-decisions/blob/main/renewals/result.json"),
    "P-REFUND": (
        "One of 24 event orders qualified. Sixteen concurrent requests for one order produced one $84 simulated refund and 16 audit entries.",
        "DOC", "https://github.com/narendranathe/lakehouse-decisions/blob/main/validation/checked.json"),
    "P-PARITY": (
        "Five metrics agreed on three local snapshots in DuckDB, Spark and Snowpark local testing. No managed warehouse ran the queries.",
        "DOC", "https://github.com/narendranathe/lakehouse-decisions/blob/main/portability/results.json"),
    "P-BATCH-REVIEW": ("A late score resolves one issue while Harbor is still short $140 in a simulated two-merchant payout. Five independent snapshots.", "DOC", "https://github.com/narendranathe/fraud-detection-ml-platform/blob/07090ef3ea52d1ca1f4f8ec2da576efd0ed02d5b/projects/batch-review/example.json"),
    "P-COVERAGE": ("50 synthetic receipt attempts covered 49 expected IDs. The missing score arrived in revision 2. Tested PostgreSQL 16, Redis 7, cache outage and four concurrent writers. Snowflake query checked in DuckDB.", "DOC", "https://github.com/narendranathe/fraud-detection-ml-platform/actions/runs/50949722247"),
    "P-FILINGS": ("117 SEC facts for three companies. NVIDIA FY2024 diluted EPS was $11.93 in the original filing and $1.19 in a later comparative.", "DOC", "https://github.com/narendranathe/portfolio-risk-analytics/blob/61b505caee1477c28db2898ac3753c030705ba3f/projects/filing-lens/facts.json"),
    "P-SETTLEMENT": ("Simulated batch B-071 balances at $1,500 with $140 allocated to the wrong merchant. Five web replays agree with SQLite.", "DOC", "https://github.com/narendranathe/fraud-detection-ml-platform/blob/99d15b9f03a9912d763d4fd855710e0e0e4ea1f3/projects/settlement-control/cases.json"),
    "P-LSTM": ("Four models missed six late records in a 411-target Kinesis holdout. A separate watchdog flags delays and silence.", "DOC", "https://github.com/narendranathe/portfolio-risk-analytics/blob/fe06055d31656f7cbf4c16d73b40c2f5b5e741fd/projects/feed-watch/example.json"),
    "P-RUST": ("The Rust release rule agreed with Python on 90 synthetic batches. Four were held, including a missing score masked by a duplicate.", "DOC", "https://github.com/narendranathe/fraud-detection-ml-platform/blob/f341d432c25c6a279594342d34903e7c4ccd6e6f/projects/score-reconciliation/example.json"),
    "P-AGENT": ("Local intent classifier routes questions to read-only data checks on synthetic rows.", "DOC", "lab/agent.mjs and lab/checks.mjs"),
    "P-CONTEXT": ("BM25 selected 601 of 3856 document tokens, retaining all required sources on eight synthetic cases at a 90-token cap per question.", "DOC", "lab/engine.mjs, lab/tokenize.mjs and lab/checks.mjs"),
    "P-PAYCHECK": ("Grouped SQL matched six gross totals and both shortcuts matched four. A separate swapped allocation fails by paycheck.", "DOC", "examples/evaluate.py and proof/paycheck-grain/demo.py"),
    "P-HOOKS": ('Coding assistant context, signed PyPI releases and a five-agent review with 51 findings and 41 distinct issues', 'DOC', 'github.com/narendranathe/repo-context-hooks, release workflow and content/posts/repo-context-hooks-supply-chain.html'),
    "P-FRAUD": ('Synthetic transactions, batch prediction API, transaction ID deduplication with automatic Kafka offset commits', 'DOC', 'github.com/narendranathe/fraud-detection-ml-platform, src/data_ingestion/kafka_consumer.py'),
    "P-FINTUNE": ('Financial sentiment service with post-inference checks and a circuit breaker', 'DOC', 'github.com/narendranathe/fintune, src/serve.py'),
    "P-TAILOR": ('Resume parsing, scoring and rendering pipeline with extraction tests', 'DOC', 'github.com/narendranathe/tailor-resume, tests/test_pdf_extractor_deep.py'),
    "P-AUTOAPPLY": ('Personal application drafting prototype using a browser extension and retrieval', 'STATED', 'Owner account. Public repository unavailable.'),
    "P-RISK": ('Five-second processing-time windows and a separate Delta writer. API reads CSV or samples.', 'DOC', 'github.com/narendranathe/portfolio-risk-analytics, src/streaming and src/api/main.py'),
}

# Present in GROUND_TRUTH.md but deliberately absent from the page.
# Anything listed here appearing in a data-gt-id is a build failure.
WITHHELD: dict[str, tuple[str, str]] = {
    "E-UPTIME": ("VERIFY", "Unconfirmed whether the 98% to 99.9% improvement was owner-driven"),
    "U-TEAM": ("VERIFY", "Verb unresolved: trained and mentored, or hired and managed"),
    "E-SCALE": ("VERIFY", "400 databases / ~70 TB / 10 servers / 15-min cadence unverified against internal records"),
    "U-4M": ("BLOCKED", "$4M savings needs a base roughly 7x documented city GMV"),
    "P-RISK-METRICS": ("BLOCKED", "15K+ records, 47.8 TPS, sub-5s, live risk views unsupported by the repo"),
    "P-RECON": ("VERIFY", "In progress, and unresolved whether it is what earlier notes call SENTINEL"),
}

SECTION_LABELS = {
    "hero": "Introduction",
    "work": "Design and delivery",
    "refresh": "Incremental refresh",
    "decisions": "Release decisions",
    "trace": "Settlement experiment",
    "videos": "Video gallery",
    "agent-demo": "Settlement demo",
    "try": "Interactive challenges",
    "about": "Career history",
    "skills": "Technical skills and score coverage",
    "proof": "Measured outcomes",
    "experience": "Experience",
    "systems": "Production systems",
    "projects": "Projects",
    "fit": "Where this fits",
    "research": "Research and writing",
    "modeling": "AI analytics and SQL",
    "reconciliation": "Financial reconciliation",
}


class Collector(HTMLParser):
    """Record every data-gt-id together with the section it sits in."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.section: str | None = None
        self.hits: list[tuple[str, str]] = []  # (id, section)

    def handle_starttag(self, tag: str, attrs_list: list) -> None:
        attrs = dict(attrs_list)
        if tag == "section" and attrs.get("id") in SECTION_LABELS:
            self.section = attrs["id"]
        gid = attrs.get("data-gt-id")
        if gid:
            for one in (x.strip() for x in gid.split(",")):
                if one:
                    self.hits.append((one, self.section or "unknown"))


def collect(html: str) -> list[tuple[str, str]]:
    p = Collector()
    p.feed(html)
    return p.hits


def build_rows(html: str, archive: str = "") -> list[dict]:
    where: dict[str, set[str]] = {}
    for prefix, page in (("", html), ("Archive / ", archive)):
        for gid, sec in collect(page):
            where.setdefault(gid, set()).add(prefix + SECTION_LABELS.get(sec, sec))

    rows = []
    for gid in sorted(where):
        claim, status, evidence = EVIDENCE.get(
            gid, ("UNKNOWN - not in the evidence table", "VERIFY", "")
        )
        rows.append({
            "id": gid,
            "claim": claim,
            "status": status,
            "evidence": evidence,
            "where_used": "; ".join(sorted(where[gid])),
        })
    return rows


def to_csv(rows: list[dict]) -> str:
    buf = io.StringIO()
    w = csv.DictWriter(
        buf, fieldnames=["id", "claim", "status", "evidence", "where_used"],
        lineterminator="\n",
    )
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true",
                    help="fail if the committed CSV is out of sync with the page")
    args = ap.parse_args()

    html = INDEX_HTML.read_text(encoding="utf-8")
    rows = build_rows(html, ARCHIVE_HTML.read_text(encoding="utf-8"))
    generated = to_csv(rows)

    problems: list[str] = []

    # A published claim with no evidence row is an uncited number.
    unknown = [r["id"] for r in rows if r["claim"].startswith("UNKNOWN")]
    if unknown:
        problems.append(f"data-gt-id with no evidence-table row: {unknown}")

    # VERIFY and BLOCKED do not ship, per GROUND_TRUTH.md.
    bad = [f'{r["id"]} ({r["status"]})' for r in rows if r["status"] not in ("DOC", "STATED")]
    if bad:
        problems.append(f"unpublishable status on a visible claim: {bad}")

    # Withheld ids must not have leaked back onto the page.
    leaked = [r["id"] for r in rows if r["id"] in WITHHELD]
    if leaked:
        problems.append(f"withheld id published: {leaked}")

    if problems:
        for p in problems:
            print(f"FAIL: {p}", file=sys.stderr)
        return 1

    if args.check:
        if not REGISTER_CSV.exists():
            print(f"FAIL: {REGISTER_CSV} missing; run this script", file=sys.stderr)
            return 1
        if REGISTER_CSV.read_text(encoding="utf-8") != generated:
            print("FAIL: claims-register.csv is stale; regenerate it", file=sys.stderr)
            return 1
        print(f"claims register in sync: {len(rows)} claims")
        return 0

    REGISTER_CSV.parent.mkdir(parents=True, exist_ok=True)
    REGISTER_CSV.write_text(generated, encoding="utf-8")
    doc = sum(1 for r in rows if r["status"] == "DOC")
    print(f"wrote {REGISTER_CSV.relative_to(REPO_ROOT)}: {len(rows)} claims "
          f"({doc} DOC, {len(rows) - doc} STATED), {len(WITHHELD)} withheld")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
