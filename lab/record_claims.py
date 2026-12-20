"""Capture races in a fresh temporary SQLite DB using JobScout's MCP tool handlers.
Run with PYTHONPATH=/path/to/job-scout/backend, see README.md for the revision.
No MCP transport, external account, credentials, LLM, or application API involved.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
import json
from direct import store
from direct.mcp_server.tools import Toolbox, TOOL_NAMES
from direct.models import NormalizedRole
from datetime import datetime, timezone

KEY = "https://jobs.example.test/role/1"


def run(n):
    with TemporaryDirectory() as tmp:
        db = str(Path(tmp) / "race.db")
        cx = store.open_db(db)
        role = NormalizedRole(url=KEY, company="Demo", title="Data Engineer",
                              location="Remote", ats="examplehub", description="Test queue")
        store.upsert_role(cx, role, datetime.now(timezone.utc), verdict="PASS",
                          score=0.9, status="digested", reasons=[])
        cx.commit()
        assert cx.execute("pragma journal_mode").fetchone()[0] == "wal"
        gate = Barrier(n)

        def claim(worker):
            tool = Toolbox(db)
            gate.wait(timeout=15)
            result = tool.claim_role(KEY, worker)
            return [worker, "claimed" if result["ok"] else result["error_code"]]

        with ThreadPoolExecutor(max_workers=n) as pool:
            claims = list(pool.map(claim, [f"W{i+1:02}" for i in range(n)]))
        winner = store.get_role(cx, KEY)["claimed_by"]
        assert Counter(code for _, code in claims) == {"claimed": 1, "already_claimed": n - 1}
        assert dict(claims)[winner] == "claimed"
        tool = Toolbox(db)
        assert tool.request_approval(KEY, winner, "Test queue")["ok"]
        denied = tool.record_outcome(KEY, "applied")
        assert not denied["ok"] and denied["error_code"] == "approval_required"
        state = store.get_role(cx, KEY)["status"]
        assert state == "awaiting_approval"
        cx.close()
        return dict(count=n, winner=winner, claims=claims, blocked=denied["error_code"], state=state)


if __name__ == "__main__":
    result = dict(tools=list(TOOL_NAMES), runs=[run(n) for n in (2, 8, 20)])
    Path(__file__).with_name("races.json").write_text(json.dumps(result, indent=2) + "\n")
    print([(r["count"], r["winner"], r["blocked"]) for r in result["runs"]])
