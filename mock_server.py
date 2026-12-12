import json
from http.server import BaseHTTPRequestHandler, HTTPServer

LOGS = {
    "service": "payment-api",
    "logs": [
        "INFO: Payment API started successfully",
        "WARN: Database connection pool utilization at 95%",
        "ERROR: Timeout acquiring database connection",
        "ERROR: Connection pool exhausted",
        "ERROR: Payment request failed - HTTP 503",
        "WARN: Request queue increasing"
    ]
}

METRICS = {
    "service": "payment-api",
    "http_error_rate_percent": 42,
    "p95_latency_ms": 8500,
    "cpu_percent": 32,
    "memory_percent": 48,
    "db_active_connections": 100,
    "db_max_connections": 100,
    "db_connection_wait_ms": 5000
}


class MockHandler(BaseHTTPRequestHandler):

    def send_json(self, status, data):
        self.send_response(status)
        self.send_header(
            "Content-Type", "application/json"
        )
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())

    def do_GET(self):
        api_key = self.headers.get("X-API-Key")

        if self.path == "/logs":
            if api_key != "demo-logs-key":
                return self.send_json(
                    403, {"error": "Access denied"}
                )
            return self.send_json(200, LOGS)

        if self.path == "/metrics":
            if api_key != "demo-metrics-key":
                return self.send_json(
                    403, {"error": "Access denied"}
                )
            return self.send_json(200, METRICS)

        self.send_json(404, {"error": "Not found"})


if __name__ == "__main__":
    print("Mock production API running on port 8001")
    print("Incident: Payment API degradation")
    HTTPServer(
        ("127.0.0.1", 8001), MockHandler
    ).serve_forever()
