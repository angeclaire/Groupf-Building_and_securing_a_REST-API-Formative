"""Task 2 - REST API in plain Python (http.server).

Endpoints:
    GET    /transactions        -> list all transactions
    GET    /transactions/{id}   -> view one transaction
    POST   /transactions        -> add a new transaction
    PUT    /transactions/{id}   -> update an existing transaction
    DELETE /transactions/{id}   -> delete a transaction

All endpoints require HTTP Basic Authentication (see _is_authorized).
Credentials come from the API_USERNAME / API_PASSWORD environment variables
(defaults: admin / momo2026, for local testing only).

Run from the project root:
    python api/server.py
"""
import base64
import binascii
import json
import os
import re
import secrets
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from dsa.parse_xml import parse_sms_xml  # noqa: E402

XML_PATH = ROOT / "data" / "modified_sms_v2.xml"
HOST, PORT = "localhost", 8000

# Task 3 - credentials for Basic Auth. Read from environment variables so the
# password is not hard-coded in the code; the defaults are for local testing only.
API_USERNAME = os.environ.get("API_USERNAME", "admin")
API_PASSWORD = os.environ.get("API_PASSWORD", "momo2026")

# In-memory store: id -> transaction (parsed once at startup)
transactions = {t["id"]: t for t in parse_sms_xml(XML_PATH)}
next_id = max(transactions, default=0) + 1

LIST_PATH = re.compile(r"^/transactions/?$")
ITEM_PATH = re.compile(r"^/transactions/(\d+)/?$")


class TransactionHandler(BaseHTTPRequestHandler):
    # ---------- helpers ----------
    def _send_json(self, status, payload=None, extra_headers=None):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else b""
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        for name, value in (extra_headers or {}).items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def _error(self, status, message):
        self._send_json(status, {"error": message})

    def _read_body(self):
        """Return the JSON body as a non-empty dict, or None if invalid."""
        try:
            length = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(length) or b"{}")
        except (ValueError, json.JSONDecodeError):
            return None
        return data if isinstance(data, dict) and data else None

    def _is_authorized(self):
        """Task 3 - Basic Authentication.

        Returns True if the request carries valid credentials. Otherwise it
        sends a 401 Unauthorized reply itself and returns False.
        """
        header = self.headers.get("Authorization", "")
        if header.startswith("Basic "):
            try:
                decoded = base64.b64decode(header[6:], validate=True).decode("utf-8")
                username, _, password = decoded.partition(":")
                # compare_digest compares in constant time (resists timing attacks)
                user_ok = secrets.compare_digest(username.encode(), API_USERNAME.encode())
                pass_ok = secrets.compare_digest(password.encode(), API_PASSWORD.encode())
                if user_ok and pass_ok:
                    return True
            except (binascii.Error, UnicodeDecodeError):
                pass  # malformed header: treat as invalid credentials

        self._send_json(
            401,
            {"error": "Unauthorized: invalid or missing credentials"},
            extra_headers={"WWW-Authenticate": 'Basic realm="MoMo API"'},
        )
        return False

    def _route(self):
        """Return (kind, id) where kind is 'list', 'item' or None."""
        path = urlparse(self.path).path
        if LIST_PATH.match(path):
            return "list", None
        match = ITEM_PATH.match(path)
        if match:
            return "item", int(match.group(1))
        return None, None

    # ---------- HTTP methods ----------
    def do_GET(self):
        if not self._is_authorized():
            return
        kind, tid = self._route()
        if kind == "list":
            self._send_json(200, list(transactions.values()))
        elif kind == "item":
            if tid in transactions:
                self._send_json(200, transactions[tid])
            else:
                self._error(404, f"Transaction {tid} not found")
        else:
            self._error(404, "Route not found")

    def do_POST(self):
        global next_id
        if not self._is_authorized():
            return
        kind, _ = self._route()
        if kind != "list":
            return self._error(404, "Route not found")
        data = self._read_body()
        if data is None:
            return self._error(400, "Request body must be a non-empty JSON object")
        data["id"] = next_id  # server assigns the id
        transactions[next_id] = data
        next_id += 1
        self._send_json(201, data)

    def do_PUT(self):
        if not self._is_authorized():
            return
        kind, tid = self._route()
        if kind != "item":
            return self._error(404, "Route not found")
        if tid not in transactions:
            return self._error(404, f"Transaction {tid} not found")
        data = self._read_body()
        if data is None:
            return self._error(400, "Request body must be a non-empty JSON object")
        data["id"] = tid  # id can't be changed
        transactions[tid].update(data)
        self._send_json(200, transactions[tid])

    def do_DELETE(self):
        if not self._is_authorized():
            return
        kind, tid = self._route()
        if kind != "item":
            return self._error(404, "Route not found")
        if tid not in transactions:
            return self._error(404, f"Transaction {tid} not found")
        del transactions[tid]
        self._send_json(200, {"message": f"Transaction {tid} deleted"})


if __name__ == "__main__":
    server = HTTPServer((HOST, PORT), TransactionHandler)
    print(f"Loaded {len(transactions)} transactions")
    print(f"API running at http://{HOST}:{PORT}/transactions  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped")
