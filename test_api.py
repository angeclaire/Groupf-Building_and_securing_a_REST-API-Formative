import base64
import json
import os
import threading
import unittest
from http.server import HTTPServer
from urllib.error import HTTPError
from urllib.request import Request, urlopen

# throwaway credentials so the tests run without prompting
os.environ.setdefault("API_USERNAME", "test-user")
os.environ.setdefault("API_PASSWORD", "test-password")

from api.server import API_PASSWORD, API_USERNAME, TransactionHandler, next_id, transactions


class RouteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), TransactionHandler)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    def test_next_id_is_above_existing_ids(self):
        self.assertGreater(next_id, max(transactions))

    def request(self, method, path, body=None, credentials=None):
        data = json.dumps(body).encode("utf-8") if body is not None else None
        credential = credentials or f"{API_USERNAME}:{API_PASSWORD}"
        headers = {
            "Authorization": "Basic " + base64.b64encode(credential.encode()).decode(),
            "Content-Type": "application/json",
        }
        req = Request(
            f"http://127.0.0.1:{self.port}{path}",
            data=data,
            headers=headers,
            method=method,
        )
        try:
            with urlopen(req) as response:
                payload = response.read()
                return response.status, json.loads(payload) if payload else None
        except HTTPError as error:
            payload = error.read()
            return error.code, json.loads(payload) if payload else None

    def test_authenticated_get(self):
        status, body = self.request("GET", "/transactions/1")
        self.assertEqual(status, 200)
        self.assertEqual(body["id"], 1)

    def test_invalid_credentials_return_401(self):
        status, body = self.request("GET", "/transactions", credentials="wrong:wrong")
        self.assertEqual(status, 401)
        self.assertIn("Unauthorized", body["error"])

    def test_post_put_delete_crud(self):
        status, created = self.request("POST", "/transactions", {"transaction_type": "test", "amount": 100})
        self.assertEqual(status, 201)
        tid = created["id"]
        status, updated = self.request("PUT", f"/transactions/{tid}", {"amount": 125})
        self.assertEqual(status, 200)
        self.assertEqual(updated["amount"], 125)
        status, deleted = self.request("DELETE", f"/transactions/{tid}")
        self.assertEqual(status, 200)
        self.assertIn("deleted", deleted["message"])

    def test_every_method_rejects_wrong_password(self):
        for method, path in (("GET", "/transactions"), ("POST", "/transactions"),
                             ("PUT", "/transactions/1"), ("DELETE", "/transactions/1")):
            status, _ = self.request(method, path, {"amount": 1}, "wrong:wrong")
            self.assertEqual(status, 401, method)

    def test_invalid_input_returns_400(self):
        for body in ({"banana": 1}, {"transaction_type": "payment"},
                     {"transaction_type": "payment", "amount": "lots"},
                     {"transaction_type": "payment", "amount": -5}):
            status, _ = self.request("POST", "/transactions", body)
            self.assertEqual(status, 400, body)

    def test_missing_record_and_wrong_method(self):
        self.assertEqual(self.request("GET", "/transactions/999999")[0], 404)
        self.assertEqual(self.request("DELETE", "/transactions")[0], 405)

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()


if __name__ == "__main__":
    unittest.main()
