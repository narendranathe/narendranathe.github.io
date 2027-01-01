#!/usr/bin/env python3
"""
Build the claims register from evidence IDs and owner-confirmed results.

Pages cite evidence IDs in data-gt-id attributes. Calculate where each claim
appears from the pages listed in PAGES.
Mark confirmed results that have no page yet as "Register only".
The generated static/claims-register.csv is itself public.

Evidence statuses:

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
PAGES: dict[str, str] = {
    "index.html": "Home",
    "impact/index.html": "Production work",
    "case-studies/index.html": "Projects",
    "case-studies/payments/index.html": "Payments project",
    "case-studies/filing-lens/index.html": "Filings project",
    "replays.html": "Demos",
    "trace/index.html": "Payment agent",
    "lab/index.html": "Experiments",
    "writing/why-distinct-loses-paychecks/index.html": "Writing",
    "writing/when-to-retry-a-reload/index.html": "Writing",
    "content/posts/repo-context-hooks-supply-chain.html": "Writing",
    "fraud-detection.html": "Fraud pipeline",
    "portfolio-risk.html": "Market pipeline",
    "fintune.html": "FinTune",
    "now/index.html": "Now",
    "resume/index.html": "HTML Resume",
}
REGISTER_CSV = REPO_ROOT / "static" / "claims-register.csv"
OWNER_CONFIRMATION = "Owner account, December 30, 2026"

# Owner-confirmed results without page copy. Once cited on a page,
# the real location replaces the fallback label automatically.
REGISTER_ONLY: tuple[str, ...] = ("OS-DEBUSSY-246",)

# id -> (claim, status, how a reader checks it)
#
# DOC entries point to evidence a reader can inspect. Use STATED for
# results supported by the owner's account or private records.
EVIDENCE: dict[str, tuple[str, str, str]] = {
    "E-PLAN": ("Teammates consult Naren about architecture, priorities, the product lifecycle, deployment planning and scheduling.", "STATED", "Owner account, December 22, 2026"),
    "P-TRACE": ("Read-only settlement workflow, 4 tools, 15 synthetic regression cases. Six false clears with totals only and zero with the browser policy on seven unsafe cases.", "DOC", "trace/engine.mjs, trace/eval.mjs, trace/EVAL.md and trace/engine.test.mjs"),
    "P-QWEN": ("Local Qwen2.5 7B constrained action selection on B-071. First prompt stopped early. Revised replay used 595 or 456 input tokens with identical payout finding.", "DOC", "trace/benchmark.mjs, trace/score_cpu.py, trace/first.json, trace/qwen.json and trace/reverse.json"),
    "M-COST": ("Moving from fixed nodes to autoscaling at Missouri S&T saved $3,200 a month.", "STATED", OWNER_CONFIRMATION),
    "P-RELEASE": ("Synthetic ledger ignores matching replays, rejects conflicting versions and tests 10,000 IDs. Eight retrieval cases keep all required evidence at 89 tokens, seven at 88.", "DOC", "lab/release.mjs, lab/engine.mjs and lab/release.test.mjs"),
    "P-KV": ("Fixed two-layer example computes 8 new KV projections instead of 40 after a two-token append.", "DOC", "lab/inference.mjs and lab/inference.test.mjs"),
    # --- ExponentHR ---
    "E-NIGHTLY": (
        "I traced silent failures at ExponentHR to nightly jobs competing for compute. "
        "We had already staggered the jobs within a fixed window. When no compute was free, jobs stopped without logging an error. "
        "Around April 2026, IT enabled up to five automatic retries. Retries cost extra compute time. The checks have been live since spring 2026. "
        "They catch three kinds of failure: a job that never started, one stuck on a step and one that crashed before recording an end time. "
        "I added error handling to record failures. I built separate checks that read SSIS run history for at least one completed run per client database. "
        "They flag jobs pending too long on one step, start missed jobs, rerun stuck jobs and alert the team. "
        "We changed how the load procedures use temporary tables. "
        "The job history shows no silent failures since those changes.",
        "STATED", OWNER_CONFIRMATION),
    "SKILL-AGENT": (
        "I used SQL Server Agent for change data capture jobs.",
        "STATED", "Owner work record, December 2026"),
    "E-REFRESH": (
        "I replaced full reloads with SQL Server change data capture in SSIS. "
        "My T-SQL merge matches changes by key so I can rerun a batch without duplicating rows.",
        "STATED", OWNER_CONFIRMATION),
    "E-LOAD-METRICS": (
        "After I replaced full reloads with change data capture at ExponentHR, load time fell "
        "from 30 minutes to under 8 minutes. Compute fell 67%, measured with server CPU metrics.",
        "STATED", OWNER_CONFIRMATION),
    "E1-CDC": ('I compared source records, captured changes and job timestamps. I repaired the stale reports in under two days.', 'STATED', 'Owner-supplied work record through December 22, 2026. Private employer evidence.'),
    "E2-CICD": (
        "Data Engineer at ExponentHR in Dallas, July 2024 to present. "
        "I’m the primary developer of a payroll warehouse that serves hundreds of companies. I own its releases and lead recovery. I manage CI/CD across four environments in Azure DevOps. "
        "I automated deployment steps for Power BI and SSRS. "
        "I ran or coordinated 15 production releases in 2026, including hotfixes.",
        "STATED", OWNER_CONFIRMATION),
    "E-CADENCE": (
        "I drove the change at ExponentHR from a release every 3 months to a planned 14-day cycle.",
        "STATED", OWNER_CONFIRMATION),
    "E-SCOPE": (
        "Three clients reported missing data. I searched every client's job history and found five more affected. "
        "IT fixed the jobs. We brought all eight up to date within two days.",
        "STATED", OWNER_CONFIRMATION),
    "E-HISTORY": (
        "I preserved descriptions by year and checked 29 report references. On a test server with about 280,000 rows, "
        "set-based joins cut query time from 66 seconds to 1.4 seconds with identical results. We shipped the change in November 2026.",
        "STATED", OWNER_CONFIRMATION),
    "E-VIEW": ('Projected up to 42 million rows at one client. SQL view matched 572,140 rows against two checks. The view was merged, awaiting release as of December 22, 2026.', 'STATED', 'Owner-supplied work record through December 22, 2026. Private employer evidence.'),
    "E-MAINT": (
        "I checked 13 maintenance batches and led a phased recovery with IT. "
        "After IT freed log space, I retried only the three failed loads. We recovered 15 databases in one day.",
        "STATED", OWNER_CONFIRMATION),
    "E-IDEM": (
        "I rebuilt the database copy tool so QA can request test databases. It handles 20 or more requests a day. Each copy once took about an hour by hand. "
        "It refuses to run against a live production server, can be rerun after a failure and removes scheduled jobs that the old cleanup left running.",
        "STATED", "Owner account, December 31, 2026"),
    "E-VALID": (
        "I built a data validation framework where each check is a row in a control table, so adding one needs no new code. "
        "The infrastructure team helped with security and connections. It runs on production data.",
        "STATED", "Owner account, December 31, 2026"),
    "E-LEAVE": (
        "I traced paid leave errors reported by four clients to rates calculated during the load, and designed a versioned table that stores each plan's rates. "
        "A teammate and I worked out the eligibility rule. The team rolled out the change, and the problem is fixed.",
        "STATED", "Owner account, December 31, 2026"),
    "E-CDC-PREP": (
        "In 2025 I tested how changing a source table affects SQL Server change data capture and wrote down safe steps for the team.",
        "STATED", "Owner work record, January 2025 to August 2026. Private employer evidence."),
    "E-RELEASES-2025": (
        "We released every three months until we started two-week sprints at the end of 2025. I supported eight releases that year, counting the platform-specific ones.",
        "STATED", "Owner work record, January 2025 to August 2026, and owner account, December 31, 2026"),
    "E-MODELS": (
        "I designed a compliance data model from scratch. I wrote the first tables and rules for expense reporting in 2025 and supported its reports in 2026.",
        "STATED", "Owner work record, January 2025 to August 2026. Private employer evidence."),
    "E-SMALLER": (
        "Corrected employee history dates for one client. Shipped two urgent production fixes in 2025. Supplied the rule that keeps contractors out of W-4 data, and a teammate made the fix. "
        "Stopped repeated time records from inflating project hours. Supported a SECURE 2.0 release.",
        "STATED", "Owner work record, January 2025 to August 2026. Private employer evidence."),
    "E-WORK-ITEMS": ("53 unique work items for 16 client organizations, January 2025 to August 2026.", "STATED", "Owner work record, January 2025 to August 2026. Private employer evidence."),
    "E-OWN": ('Authored 132 of 186 merged code PRs across seven repositories, started the weekly sprint meeting and wrote 13 guides including the IT runbook.', 'STATED', 'Owner-supplied work record through December 22, 2026. Private employer evidence.'),
    "E3-FABRIC": ("I added primary keys to our reporting tables so they could be mirrored into Microsoft Fabric. They are mirrored now.", "STATED", "Owner account, December 31, 2026"),
    "E-PYTHON": ("I use Python scripts at ExponentHR for work such as automation, data checks or deployment steps.", "STATED", "Owner account, December 31, 2026"),
    "E-PYSPARK": ("I write PySpark notebooks in Microsoft Fabric and Databricks at ExponentHR that read or write Delta Lake tables.", "STATED", "Owner account, December 31, 2026"),
    "E-POWERBI": ("I build Power BI models and measures at ExponentHR. I automated how reports are released through Azure DevOps.", "STATED", "Owner account, December 31, 2026"),
    "E-GENIE": ("I am defining joins and metrics for Databricks AI/BI Genie across nine business areas at ExponentHR. This work is ongoing.", "STATED", OWNER_CONFIRMATION),
    # --- Certification ---
    "CERT-DP700": (
        "Microsoft Certified Fabric Data Engineer Associate (DP-700)", "DOC",
        "https://learn.microsoft.com/en-us/users/narendranathedara-5832/credentials/5e2a5d5c02717f71"),
    # --- Missouri S&T ---
    "M1": ('Flagged a memory leak four hours before a projected outage', 'STATED', 'Current resume, Missouri S&T'),
    "M2": ("At Missouri S&T I tuned the thresholds by service and cut about 250 false alarms a week.", "STATED", OWNER_CONFIRMATION),
    "M3": ("Moved workloads from 20 fixed nodes to an autoscaling Azure Kubernetes Service cluster of 4 to 8 nodes", "STATED", "Employment record; no public artifact"),
    "M4": ("Co-authored study comparing VADER and RoBERTa sentiment analysis of museum reviews", "DOC", "DOI 10.1080/10495142.2025.2525123"),
    # --- C2FO ---
    "C-SQL": ("SQL-driven product and user-behavior analysis on a B2B fintech working-capital platform", "STATED", "Employment record; no public artifact"),
    "C-PRD": ("Wrote product requirements documents (PRDs) for the preferred-offers tool and reviewed the supplier withdrawal workflow with operations.", "STATED", "Owner work account"),
    "C-CSPO": ("Certified Scrum Product Owner", "DOC", "Scrum Alliance certification"),
    # --- Udaan ---
    "U-DATA-TOOLS": ("Operational data integration and reporting with SQL, Excel automation, Azure Synapse Analytics, SSIS and SSRS", "STATED", "Owner-confirmed; no public artifact"),
    "U-FORECAST": ("Prepared inventory reporting and used demand forecasts for sourcing.", "STATED", "Owner work account"),
    "U-FULFILL": ("At Udaan I used demand forecasts to plan inventory. Our team filled 99.3% of orders during the launch.", "STATED", OWNER_CONFIRMATION),
    "U-RCA": ("Root-cause analysis on recurring value-chain failures with process flows rewritten", "DOC", "2021 resume"),
    "U-BCP": ("Business continuity plan devised and executed to keep delivery cycles running through application downtime", "DOC", "2021 resume"),
    # --- Zomato ---
    "Z-DATA-TOOLS": ("Data preparation and reporting using SQL, Python, Excel/VBA, Google BigQuery, SSIS, SSRS, Periscope, Redash and Tableau", "STATED", "Owner-confirmed; no public artifact"),
    "Z-COMP": ("I managed 300 restaurant accounts and replaced weekly reports with a live feed of competitor prices and delivery times.", "STATED", "Owner work account"),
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
        "Three accepted events, one duplicate and one conflict. The Apache Iceberg ledger showed $231 available after rollback and replay on sample data.",
        "DOC", "https://github.com/narendranathe/lakehouse-decisions/blob/main/renewals/result.json"),
    "P-REFUND": (
        "One of 24 event orders qualified. SQLite approved one simulated $84 refund and logged all 16 concurrent requests for the same order. DuckDB reads the reporting data. "
        "Across both projects, 26 checks passed on sample data (13 refund, 10 renewal and 3 validation checks).",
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
    "OS-DEBUSSY": (
        "I preserved table and column descriptions during warehouse ingestion. Merged December 2026.",
        "DOC", "https://github.com/debussy-labs/debussy/pull/245"),
    "OS-DEBUSSY-246": (
        "Debussy #246 was in review on December 30, 2026.",
        "DOC", "https://github.com/debussy-labs/debussy/pull/246"),
    "OS-MEX": (
        "I added two checks for incomplete or unused notes. One flags missing metadata. The other finds patterns that no routing or context file references. Merged August 2026.",
        "DOC", "https://github.com/mex-memory/mex/pull/126"),
    "P-HOOKS": (
        "My Python package carries project notes between coding sessions. A Git tag triggers GitHub Actions to build and sign each PyPI release. "
        "A five-agent review returned 51 findings and 41 distinct issues.",
        "DOC", "https://github.com/narendranathe/repo-context-hooks/blob/main/.github/workflows/publish.yml and content/posts/repo-context-hooks-supply-chain.html"),
    "P-FRAUD": ('Synthetic transactions, batch prediction API, transaction ID deduplication with automatic Kafka offset commits', 'DOC', 'github.com/narendranathe/fraud-detection-ml-platform, src/data_ingestion/kafka_consumer.py'),
    "P-FINTUNE": ('Financial sentiment service with post-inference checks and a circuit breaker', 'DOC', 'github.com/narendranathe/fintune, src/serve.py'),
    "P-RISK": (
        "I used Apache Spark Structured Streaming with PySpark to group Kafka market events by symbol in five-second processing-time windows on sample data. "
        "A separate Delta Lake writer saves the event time, Kafka record timestamp and ingestion time. The API reads CSV or samples.",
        "DOC", "https://github.com/narendranathe/portfolio-risk-analytics/tree/7ca6b219c4a52c86a95a6cdf0c079f1d97059d81/src/streaming and src/api/main.py"),
}

# Withheld claims are build failures even if someone adds an evidence row.
WITHHELD: dict[str, tuple[str, str]] = {
    "E-UPTIME": ("VERIFY", "No public source yet"),
    "U-TEAM": ("VERIFY", "No public source yet"),
    "E-SCALE": ("VERIFY", "No public source yet"),
    "U-4M": ("BLOCKED", "No public source yet"),
    "P-RISK-METRICS": ("BLOCKED", "No public source yet"),
    "P-RECON": ("VERIFY", "No public source yet"),
}

class Collector(HTMLParser):
    """Record every data-gt-id on a page."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.hits: list[str] = []

    def handle_starttag(self, tag: str, attrs_list: list) -> None:
        gid = dict(attrs_list).get("data-gt-id") or ""
        self.hits += [one.strip() for one in gid.split(",") if one.strip()]


def collect(html: str) -> list[str]:
    p = Collector()
    p.feed(html)
    return p.hits


def build_rows() -> list[dict]:
    where: dict[str, set[str]] = {}
    for path, label in PAGES.items():
        for gid in collect((REPO_ROOT / path).read_text(encoding="utf-8")):
            where.setdefault(gid, set()).add(label)
    for gid in REGISTER_ONLY:
        where.setdefault(gid, {"Register only"})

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

    rows = build_rows()
    generated = to_csv(rows)

    problems: list[str] = []

    # A published claim with no evidence row is an uncited number.
    unknown = [r["id"] for r in rows if r["claim"].startswith("UNKNOWN")]
    if unknown:
        problems.append(f"data-gt-id with no evidence-table row: {unknown}")

    # VERIFY and BLOCKED do not ship, including register-only claims.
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
