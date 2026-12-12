import argparse
import json
import time

from agent import run_agent
from tools import SRETools


def heading(title):
    print("\n" + "=" * 65)
    print(title)
    print("=" * 65)


def investigate():
    heading("DEMO 1: AUTONOMOUS INCIDENT INVESTIGATION")

    run_agent(
        "Investigate the payment-api incident. "
        "Determine why requests are returning HTTP 503."
    )


def permissions():
    heading("DEMO 2: LEAST-PRIVILEGE AUTHORIZATION")

    agent = SRETools()
    agent.authenticate()

    for tool in [
        "get_application_logs",
        "get_application_metrics",
        "get_database_credentials"
    ]:
        print(f"\n[REQUEST] {tool}")
        result = agent.execute_tool(tool)

        if "error" in result:
            print(json.dumps(result, indent=2))
        else:
            print("[RESULT] Access granted")


def unauthorized():
    heading("DEMO 3: UNAUTHORIZED ACTION PREVENTION")

    agent = SRETools()

    print("[TEST] Attempt to restart payment-api")

    result = agent.execute_tool("restart_application")
    print(json.dumps(result, indent=2))


def expiry():
    heading("DEMO 4: SHORT-LIVED AUTHORIZATION")

    agent = SRETools()
    agent.authenticate()

    print("\n[TEST] Before expiration")
    result = agent.execute_tool("get_application_logs")
    print("Result:", result.get("error", "Access granted"))

    print("\n[WAIT] Waiting for token expiration")

    for remaining in range(16, 0, -1):
        print(f"\rRemaining: {remaining:2d}s", end="", flush=True)
        time.sleep(1)

    print("\n\n[TEST] After expiration")

    result = agent.execute_tool("get_application_logs")
    print(json.dumps(result, indent=2))


def audit():
    heading("DEMO 5: INDEPENDENT VAULT AUDIT TRAIL")

    paths = {
        "auth/approle/login",
        "secret/data/sre/logs",
        "secret/data/sre/metrics",
        "secret/data/admin/database"
    }

    events = []

    with open("/tmp/vault-agent-audit.log") as f:
        for line in f:
            event = json.loads(line)
            request = event.get("request", {})

            if (
                event.get("type") == "response"
                and request.get("path") in paths
            ):
                events.append(event)

    print(f"{'TIME (UTC)':<12} {'RESOURCE':<32} {'OUTCOME'}")
    print("-" * 65)

    for event in events[-10:]:
        request = event["request"]
        timestamp = event["time"][11:19]
        resource = request["path"]
        error = event.get("error")

        if error:
            status = "\033[91mERROR\033[0m"
        else:
            status = "\033[92mNO ERROR\033[0m"

        print(f"{timestamp:<12} {resource:<32} {status}")

        if error:
            reason = " ".join(error.split())
            print(f"  Reason: {reason}")
            print(f"  Request ID: {request.get('id')}")

    print("-" * 65)
    print("Source: Vault audit device")
    print("Showing latest 10 matching response records")


if __name__ == "__main__":
    demos = {
        "investigate": investigate,
        "permissions": permissions,
        "unauthorized": unauthorized,
        "expiry": expiry,
        "audit": audit
    }

    parser = argparse.ArgumentParser(
        description="Zero-Trust AI Agent with HashiCorp Vault"
    )

    parser.add_argument("demo", choices=demos.keys())
    args = parser.parse_args()

    demos[args.demo]()
