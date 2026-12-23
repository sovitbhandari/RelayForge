"""Run the Phase 2 Northstar vertical slice against the local stack."""

from __future__ import annotations

import sys
import time
from uuid import uuid4

import httpx

API = "http://localhost:8000"
SIM = "http://localhost:8090"
PASSWORD = "RelayForge-Demo-Only-1"


def login(email: str) -> tuple[str, str]:
    response = httpx.post(f"{API}/api/v1/auth/login", json={"email": email, "password": PASSWORD}, timeout=10)
    response.raise_for_status()
    token = response.json()["access_token"]
    orgs = httpx.get(f"{API}/api/v1/organizations", headers={"Authorization": f"Bearer {token}"}, timeout=10)
    orgs.raise_for_status()
    northstar = next(item for item in orgs.json() if item["slug"] == "northstar-software")
    return token, northstar["id"]


def wait_for(predicate, timeout: float = 45.0):
    deadline = time.time() + timeout
    last = None
    while time.time() < deadline:
        last = predicate()
        if last:
            return last
        time.sleep(1)
    raise SystemExit(f"Timed out. Last value: {last}")


def main() -> None:
    httpx.post(f"{SIM}/sim/v1/admin/reset", timeout=10).raise_for_status()
    owner_token, org_id = login("olivia.t@example.org")
    approver_token, _ = login("yuki.t@example.com")
    headers = {"Authorization": f"Bearer {owner_token}", "X-Organization-Id": org_id}
    source_event_id = f"demo-{uuid4().hex[:8]}"
    submitted = httpx.post(
        f"{API}/api/v1/events",
        headers=headers,
        json={
            "source": "northstar-support",
            "source_event_id": source_event_id,
            "event_type": "support.ticket.created",
            "ticket_id": "NS-1001",
        },
        timeout=10,
    )
    submitted.raise_for_status()
    print("submitted", submitted.json()["id"], submitted.json()["processing_status"])
    previous_execution_ids = {
        item["id"] for item in httpx.get(f"{API}/api/v1/executions", headers=headers, timeout=10).json()
    }

    def pending():
        approvals = httpx.get(f"{API}/api/v1/approvals", headers=headers, timeout=10).json()
        return next((item for item in approvals if item["status"] == "pending"), None)

    approval = wait_for(pending)
    print("approval", approval["id"], approval["target_resource"])
    decided = httpx.post(
        f"{API}/api/v1/approvals/{approval['id']}/approve",
        headers={"Authorization": f"Bearer {approver_token}", "X-Organization-Id": org_id},
        json={"action_params": approval["action_params"], "comment": "Approved in local demo"},
        timeout=15,
    )
    decided.raise_for_status()

    def succeeded():
        executions = httpx.get(f"{API}/api/v1/executions", headers=headers, timeout=10).json()
        return next(
            (
                item
                for item in executions
                if item["status"] == "succeeded" and item["id"] not in previous_execution_ids
            ),
            None,
        )

    execution = wait_for(succeeded)
    actions = httpx.get(f"{SIM}/sim/v1/actions", timeout=10).json()["items"]
    print("execution", execution["id"], execution["status"])
    print("simulated_actions", len(actions))
    duplicate = httpx.post(
        f"{API}/api/v1/events",
        headers=headers,
        json={
            "source": "northstar-support",
            "source_event_id": source_event_id,
            "event_type": "support.ticket.created",
            "ticket_id": "NS-1001",
        },
        timeout=10,
    )
    duplicate.raise_for_status()
    print("duplicate", duplicate.json()["duplicate"])
    if len(actions) != 1 or not duplicate.json()["duplicate"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
