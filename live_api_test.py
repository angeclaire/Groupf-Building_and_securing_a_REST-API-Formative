import base64
import json
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from api.server import API_PASSWORD, API_USERNAME  # asks for them if not set


BASE = "http://localhost:8000"
AUTH = "Basic " + base64.b64encode(f"{API_USERNAME}:{API_PASSWORD}".encode()).decode("ascii")
OUT = Path("test_output")
OUT.mkdir(exist_ok=True)


def call(method, path, body=None, auth=AUTH):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    request = Request(
        BASE + path,
        data=data,
        headers={"Authorization": auth, "Content-Type": "application/json"},
        method=method,
    )
    try:
        with urlopen(request) as response:
            status = response.status
            payload = response.read().decode("utf-8")
    except HTTPError as error:
        status = error.code
        payload = error.read().decode("utf-8")
    return status, payload


def save(name, status, payload):
    (OUT / name).write_text(f"HTTP {status}\n{payload}\n", encoding="utf-8")


status, payload = call("GET", "/transactions/1")
save("01_authenticated_get.txt", status, payload)

status, payload = call(
    "GET",
    "/transactions",
    auth="Basic " + base64.b64encode(b"wrong:wrong").decode("ascii"),
)
save("02_unauthorized.txt", status, payload)

status, payload = call(
    "POST",
    "/transactions",
    {"transaction_type": "payment", "amount": 1500, "receiver": "Test Shop"},
)
save("03_post.txt", status, payload)
created = json.loads(payload)
tid = created["id"]

status, payload = call("PUT", f"/transactions/{tid}", {"amount": 1750})
save("04_put.txt", status, payload)

status, payload = call("DELETE", f"/transactions/{tid}")
save("05_delete.txt", status, payload)
