import json
import os
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "python"))
from wecom_api import WeComAPI, WeComAPIError  # noqa: E402

CALLS = []


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _reply(self, obj):
        b = json.dumps(obj).encode()
        self.send_response(200)
        self.send_header("X-Request-Id", "rid-1")
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        CALLS.append(("GET", u.path, q, self.headers.get("Authorization")))
        if u.path == "/open/v1/customer/list":
            nxt = None if q.get("cursor") == "c2" else "c2"
            self._reply({"errCode": 0, "data": {"dataList": [{"vid": 3 if nxt else 4}], "nextCursor": nxt}})
        elif u.path == "/open/v1/chat/command/single/request":
            self._reply({"errCode": 0, "data": {"commandVos": [{"commandState": 3}]}})
        else:
            self._reply({"errCode": 40010, "errMsg": "bad param"})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        CALLS.append(("POST", self.path, body, self.headers.get("Authorization")))
        self._reply({"errCode": 0, "errMsg": "", "data": 9})


class ClientTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.api = WeComAPI(f"http://127.0.0.1:{cls.srv.server_port}", "tok", "corp-example", biz_id=1)

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def setUp(self):
        CALLS.clear()

    def test_send_group_at_all(self):
        self.assertEqual(self.api.send_group_text(2, 5, "大家好", at_all=True), 9)
        method, path, body, auth = CALLS[0]
        self.assertEqual(path, "/open/v1/chat/send/group")
        self.assertEqual(auth, "Bearer tok")
        self.assertEqual(body["toRemoteId"], 5)
        self.assertEqual(body["message"]["ats"], [{"atName": "所有人", "atRemoteId": 0}])
        self.assertTrue(body["requestUuid"].isupper())

    def test_wait_delivered(self):
        self.assertTrue(self.api.wait_delivered(2, 9, timeout=2))

    def test_iter_customers_follows_cursor(self):
        self.assertEqual([c["vid"] for c in self.api.iter_customers(2)], [3, 4])
        self.assertEqual(CALLS[1][2]["cursor"], "c2")
        self.assertEqual(CALLS[0][2]["bizId"], "1")

    def test_error(self):
        with self.assertRaises(WeComAPIError) as cm:
            self.api.get_announcement(2, 5)
        self.assertEqual(cm.exception.err_code, 40010)
        self.assertEqual(cm.exception.request_id, "rid-1")


if __name__ == "__main__":
    unittest.main()
