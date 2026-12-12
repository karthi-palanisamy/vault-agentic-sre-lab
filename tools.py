import json
import os
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from datetime import datetime, timezone

VAULT_ADDR = "http://127.0.0.1:8200"


def request_json(url, headers=None, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None

    req = Request(
        url,
        data=data,
        headers={
            "Content-Type": "application/json",
            **(headers or {})
        }
    )

    with urlopen(req, timeout=120) as response:
        return json.loads(response.read())


def audit_event(tool, status):
    event = {
        "time": datetime.now(timezone.utc).isoformat(),
        "tool": tool,
        "status": status
    }

    with open("agent-audit.log", "a") as f:
        f.write(json.dumps(event) + "\n")

    print(f"[AUDIT] {tool}: {status}")


class SRETools:

    def __init__(self):
        self.token = None

    def authenticate(self):
        result = request_json(
            f"{VAULT_ADDR}/v1/auth/approle/login",
            payload={
                "role_id": os.environ["ROLE_ID"],
                "secret_id": os.environ["SECRET_ID"]
            }
        )

        self.token = result["auth"]["client_token"]
        ttl = result["auth"]["lease_duration"]

        print(f"[VAULT] Agent authenticated. TTL: {ttl}s")

    def read_secret(self, path):
        result = request_json(
            f"{VAULT_ADDR}/v1/secret/data/{path}",
            headers={"X-Vault-Token": self.token}
        )

        return result["data"]["data"]

    def get_application_logs(self):
        secret = self.read_secret("sre/logs")

        return request_json(
            "http://127.0.0.1:8001/logs",
            headers={"X-API-Key": secret["api_key"]}
        )

    def get_application_metrics(self):
        secret = self.read_secret("sre/metrics")

        return request_json(
            "http://127.0.0.1:8001/metrics",
            headers={"X-API-Key": secret["api_key"]}
        )

    def get_database_credentials(self):
        self.read_secret("admin/database")
        return {"status": "Access granted; values withheld"}

    def execute_tool(self, name):
        allowed_tools = {
            "get_application_logs": self.get_application_logs,
            "get_application_metrics": self.get_application_metrics,
            "get_database_credentials": self.get_database_credentials
        }

        if name not in allowed_tools:
            audit_event(name, "UNKNOWN_TOOL")
            return {"error": "Tool not permitted"}

        try:
            result = allowed_tools[name]()
            audit_event(name, "ALLOWED")
            return result

        except HTTPError as error:
            audit_event(name, f"HTTP_{error.code}")
            return {
                "error": "Request rejected",
                "status": error.code
            }


if __name__ == "__main__":
    agent = SRETools()
    agent.authenticate()

    for tool in [
        "get_application_logs",
        "get_application_metrics",
        "get_database_credentials"
    ]:
        print(f"\n--- {tool} ---")
        print(json.dumps(agent.execute_tool(tool), indent=2))
