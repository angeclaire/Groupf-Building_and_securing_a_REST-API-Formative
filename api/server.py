"""Task 2 - REST API in plain Python (http.server).

Endpoints:
    GET    /transactions        -> list all transactions
    GET    /transactions/{id}   -> view one transaction
    POST   /transactions        -> add a new transaction
    PUT    /transactions/{id}   -> update an existing transaction
    DELETE /transactions/{id}   -> delete a transaction

All endpoints require HTTP Basic Authentication (see _is_authorized).
When the server starts it asks for a username and password (or reads the
API_USERNAME / API_PASSWORD environment variables). No password is stored in
the code.

Run from the project root:
    python api/server.py
"""
import base64
import binascii
import getpass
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

MAX_BODY_BYTES = 10_000


# Task 3 - credentials for Basic Auth are never written in the code.
# They are read from the environment if set, otherwise typed in at startup.
API_USERNAME = os.environ.get("API_USERNAME") or input("API username: ").strip()
API_PASSWORD = os.environ.get("API_PASSWORD") or getpass.getpass("API password: ")
if not API_USERNAME or not API_PASSWORD:
    sys.exit("The username and password cannot be empty.")

TEXT_FIELDS = {"transaction_type", "sender", "receiver", "timestamp",
               "transaction_id", "body"}
NUMBER_FIELDS = {"amount", "fee", "balance_after"}

# In-memory store: id -> transaction (parsed once at startup)
transactions = {t["id"]: t for t in parse_sms_xml(XML_PATH)}
next_id = max(transactions, default=0) + 1

def validate(data, is_new):
    """Return an error message for bad input, or None if it is acceptable."""
    unknown = set(data) - TEXT_FIELDS - NUMBER_FIELDS - {"id"}
    if unknown:
        return f"Unknown field(s): {', '.join(sorted(unknown))}"
    if is_new:
        missing = [f for f in ("transaction_type", "amount") if data.get(f) is None]
        if missing:
            return f"Missing required field(s): {', '.join(missing)}"
    for field, value in data.items():
        if field in NUMBER_FIELDS and value is not None:
            # bool is a subclass of int, so it is rejected explicitly
            if type(value) is not int or value < 0:
                return f"{field} must be a whole number, 0 or more"
        if field in TEXT_FIELDS and value is not None and not isinstance(value, str):
            return f"{field} must be text"
    if "transaction_type" in data and not (data["transaction_type"] or "").strip():
        return "transaction_type cannot be empty"
    if "amount" in data and data["amount"] is None:
        return "amount cannot be null"
    return None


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
            if not 0 <= length <= MAX_BODY_BYTES:  # a negative length would hang
                return None
            data = json.loads(self.rfile.read(length) or b"{}")
        except (ValueError, RecursionError):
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

    def _method_not_allowed(self, allowed):
        self._send_json(405, {"error": f"Method not allowed. Use: {allowed}"},
                        {"Allow": allowed})

    def do_PATCH(self):
        if not self._is_authorized():
            return
        kind, _ = self._route()
        if kind is None:
            return self._error(404, "Route not found")
        self._method_not_allowed("GET, POST" if kind == "list" else "GET, PUT, DELETE")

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
        if kind == "item":
            return self._method_not_allowed("GET, PUT, DELETE")
        if kind != "list":
            return self._error(404, "Route not found")
        data = self._read_body()
        if data is None:
            return self._error(400, "Request body must be a non-empty JSON object")
        problem = validate(data, is_new=True)
        if problem:
            return self._error(400, problem)
        data.pop("id", None)
        # every new record gets the same core fields as a parsed one
        record = {field: None for field in
                  ("transaction_type", "amount", "fee", "balance_after",
                   "sender", "receiver", "timestamp", "transaction_id")}
        record.update(data)
        record["id"] = next_id  # server assigns the id
        transactions[next_id] = record
        next_id += 1
        self._send_json(201, record, {"Location": f"/transactions/{record['id']}"})

    def do_PUT(self):
        if not self._is_authorized():
            return
        kind, tid = self._route()
        if kind == "list":
            return self._method_not_allowed("GET, POST")
        if kind != "item":
            return self._error(404, "Route not found")
        if tid not in transactions:
            return self._error(404, f"Transaction {tid} not found")
        data = self._read_body()
        if data is None:
            return self._error(400, "Request body must be a non-empty JSON object")
        problem = validate(data, is_new=False)
        if problem:
            return self._error(400, problem)
        data["id"] = tid  # id can't be changed
        transactions[tid].update(data)
        self._send_json(200, transactions[tid])

    def do_DELETE(self):
        if not self._is_authorized():
            return
        kind, tid = self._route()
        if kind == "list":
            return self._method_not_allowed("GET, POST")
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
