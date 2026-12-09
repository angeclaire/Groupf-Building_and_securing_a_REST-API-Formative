import base64
import json
import threading
import unittest
from http.server import HTTPServer
from urllib.error import HTTPError
from urllib.request import Request, urlopen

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


if __name__ == "__main__":
    unittest.main()
