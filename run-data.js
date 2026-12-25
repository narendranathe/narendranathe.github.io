// Synthetic fixtures from github.com/narendranathe/lakehouse-decisions
const runs = {
  "returns": {
    "synthetic": true,
    "events_by_order": {
      "A17": [
        "shipped",
        "return_requested",
        "received",
        "inspection_passed"
      ],
      "B42": [
        "shipped",
        "return_requested",
        "inspection_passed",
        "received"
      ]
    },
    "paid_cents_each": 8400,
    "initial_state": {
      "A17": "ready",
      "B42": "hold"
    },
    "initial_cohort": {
      "orders": 2,
      "events": 8,
      "needs_inspection": 1,
      "refunded": 0,
      "refunded_cents": 0,
      "version": 0
    },
    "first_attempts": [
      {
        "order_id": "A17",
        "outcome": "refund_issued",
        "reason": "The returned item passed inspection after receipt.",
        "paid_cents": 8400,
        "based_on_seq": 4,
        "latest_tick": 4,
        "issued_cents": 8400
      },
      {
        "order_id": "B42",
        "outcome": "hold",
        "reason": "A passing inspection is required after receipt.",
        "paid_cents": 8400,
        "based_on_seq": 8,
        "latest_tick": 4,
        "issued_cents": 0
      }
    ],
    "A17_retry_cents": 0,
    "after_retry": {
      "orders": 2,
      "events": 9,
      "needs_inspection": 1,
      "refunded": 1,
      "refunded_cents": 8400,
      "version": 1
    },
    "B42_after_new_inspection": {
      "order_id": "B42",
      "outcome": "refund_issued",
      "reason": "The returned item passed inspection after receipt.",
      "paid_cents": 8400,
      "based_on_seq": 10,
      "latest_tick": 7,
      "issued_cents": 8400
    },
    "reviewer_cohort": {
      "orders": 2,
      "events": 11,
      "needs_inspection": 0,
      "refunded": 2,
      "refunded_cents": 16800,
      "version": 2
    },
    "delta_rows_appended": [
      8,
      1,
      2,
      0
    ],
    "assistant": {
      "requests": 24,
      "cold_scans": 2,
      "cache_hits": 19,
      "third_cold_scan": "Cold scan quota exhausted."
    }
  },
  "budget": {
    "history": [
      {
        "id": "plan-01",
        "status": "accepted",
        "balance_cents": 25000,
        "reserved_cents": 1200,
        "available_cents": 23800
      },
      {
        "id": "mail-14",
        "status": "accepted",
        "balance_cents": 25000,
        "reserved_cents": 1900,
        "available_cents": 23100,
        "evidence": {
          "parser": "renewal-line/v1",
          "span": [
            61,
            67
          ],
          "text": "$19.00"
        }
      },
      {
        "id": "bank-38",
        "status": "accepted",
        "balance_cents": 23100,
        "reserved_cents": 0,
        "available_cents": 23100
      },
      {
        "id": "bank-38",
        "status": "duplicate",
        "balance_cents": 23100,
        "reserved_cents": 0,
        "available_cents": 23100
      },
      {
        "id": "bank-38",
        "status": "rejected",
        "balance_cents": 23100,
        "reserved_cents": 0,
        "available_cents": 23100,
        "reason": "same ID with conflicting data"
      }
    ],
    "snapshots": 3,
    "unique_events": 3,
    "full_rebuild_matches": true,
    "drill": {
      "rolled_back": {
        "balance_cents": 25000,
        "reserved_cents": 1900,
        "available_cents": 23100
      },
      "replayed": {
        "balance_cents": 23100,
        "reserved_cents": 0,
        "available_cents": 23100
      }
    }
  },
  "notice": {
    "opening_cents": 25000,
    "events": [
      {
        "id": "plan-01",
        "kind": "plan",
        "date": "2026-12-01",
        "merchant": "Streambox",
        "due": "2026-12-28",
        "cents": 1200
      },
      {
        "id": "mail-14",
        "kind": "notice",
        "date": "2026-12-22",
        "body": "Hi Sam,\nYour Streambox subscription renews on 2026-12-28 for $19.00.\nThanks for being a member."
      },
      {
        "id": "bank-38",
        "kind": "charge",
        "date": "2026-12-28",
        "merchant": "Streambox",
        "due": "2026-12-28",
        "cents": 1900
      },
      {
        "id": "bank-38",
        "kind": "charge",
        "date": "2026-12-28",
        "merchant": "Streambox",
        "due": "2026-12-28",
        "cents": 1900
      },
      {
        "id": "bank-38",
        "kind": "charge",
        "date": "2026-12-28",
        "merchant": "Streambox",
        "due": "2026-12-28",
        "cents": 19000
      }
    ]
  },
  "validation": {
    "environment": {
      "architecture": "x86_64",
      "os": "Linux",
      "packages": {
        "deltalake": "1.7.0",
        "duckdb": "1.5.4",
        "pyarrow": "25.0.1",
        "pyiceberg": "0.12.0"
      },
      "python": "3.12.16",
      "sqlite": "3.55.0"
    },
    "passed": {
      "refunds": 13,
      "renewals": 10,
      "validation": 3
    },
    "scenarios": {
      "concurrent_retries": {
        "audit_rows": 16,
        "connections": 16,
        "delta_cents": 8400,
        "issued_cents": 8400,
        "outcomes": {
          "already_refunded": 15,
          "refund_issued": 1
        },
        "rows_exported_after_race_and_replay": [
          1,
          0
        ]
      },
      "ordering": {
        "eligible_sequence": [
          "shipped",
          "return_requested",
          "received",
          "inspection_passed"
        ],
        "outcomes": {
          "hold": 23,
          "refund_issued": 1
        },
        "tested": 24
      },
      "restart": {
        "bills": 25,
        "opening_cents": 100000,
        "passes": [
          {
            "available_cents": 52500,
            "outcomes": {
              "accepted": 75,
              "duplicate": 25,
              "rejected": 25
            },
            "snapshots": 75
          },
          {
            "available_cents": 52500,
            "outcomes": {
              "duplicate": 100,
              "rejected": 25
            },
            "snapshots": 75
          }
        ],
        "records_per_pass": 125
      }
    },
    "synthetic": true,
    "total_passed": 26
  }
};
