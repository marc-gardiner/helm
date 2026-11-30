"""Stands in for a read-only CLI that prints JSON with source field names (tests/features/test_loader.py)."""
import json

print(json.dumps({"engineers": [{"person": "devi-menon", "squad": "ledger", "performance": "exceeds"}]}))
