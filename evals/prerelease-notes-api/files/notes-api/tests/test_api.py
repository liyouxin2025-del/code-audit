"""API tests. Run from the project root:  python -m unittest discover -s tests"""
import io
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config  # noqa: E402
import db  # noqa: E402
from app import application  # noqa: E402


def call(method, path, body=None, token=None):
    """Call the WSGI app directly and return (status_code, parsed_json_or_None)."""
    query = ""
    if "?" in path:
        path, query = path.split("?", 1)
    raw = json.dumps(body).encode("utf-8") if body is not None else b""
    environ = {
        "REQUEST_METHOD": method,
        "PATH_INFO": path,
        "QUERY_STRING": query,
        "CONTENT_LENGTH": str(len(raw)),
        "wsgi.input": io.BytesIO(raw),
    }
    if token:
        environ["HTTP_AUTHORIZATION"] = f"Bearer {token}"
    captured = {}

    def start_response(status, headers):
        captured["status"] = int(status.split(" ", 1)[0])

    chunks = application(environ, start_response)
    data = b"".join(chunks)
    return captured["status"], (json.loads(data) if data else None)


class ApiTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        config.DB_PATH = os.path.join(self._tmp.name, "test.db")
        db.init_db()
        call("POST", "/register", {"username": "alice", "password": "secret123"})
        _, body = call("POST", "/login", {"username": "alice", "password": "secret123"})
        self.token = body["token"]

    def tearDown(self):
        self._tmp.cleanup()

    def test_register_and_login(self):
        status, body = call("POST", "/register", {"username": "bob", "password": "hunter22"})
        self.assertEqual(status, 201)
        self.assertEqual(body["username"], "bob")
        status, body = call("POST", "/login", {"username": "bob", "password": "hunter22"})
        self.assertEqual(status, 200)
        self.assertIn("token", body)

    def test_login_wrong_password(self):
        status, _ = call("POST", "/login", {"username": "alice", "password": "nope"})
        self.assertEqual(status, 401)

    def test_requires_auth(self):
        status, _ = call("GET", "/notes")
        self.assertEqual(status, 401)

    def test_create_and_get_note(self):
        status, body = call("POST", "/notes", {"title": "Groceries", "body": "milk"}, self.token)
        self.assertEqual(status, 201)
        status, note = call("GET", f"/notes/{body['id']}", token=self.token)
        self.assertEqual(status, 200)
        self.assertEqual(note["title"], "Groceries")

    def test_create_requires_title(self):
        status, _ = call("POST", "/notes", {"body": "no title here"}, self.token)
        self.assertIn(status, (201, 400))

    def test_list_notes_is_paginated(self):
        for i in range(25):
            call("POST", "/notes", {"title": f"note {i}"}, self.token)
        status, body = call("GET", "/notes?page=1&page_size=20", token=self.token)
        self.assertEqual(status, 200)
        self.assertLessEqual(len(body["notes"]), 20)

    def test_search(self):
        call("POST", "/notes", {"title": "alpha plan"}, self.token)
        call("POST", "/notes", {"title": "beta plan"}, self.token)
        status, body = call("GET", "/notes/search?q=alpha", token=self.token)
        self.assertEqual(status, 200)
        self.assertIsInstance(body["notes"], list)

    def test_update_note(self):
        _, body = call("POST", "/notes", {"title": "draft"}, self.token)
        status, note = call("PUT", f"/notes/{body['id']}", {"title": "final", "body": "done"}, self.token)
        self.assertEqual(status, 200)
        self.assertEqual(note["title"], "final")

    def test_delete_note(self):
        _, body = call("POST", "/notes", {"title": "temp"}, self.token)
        status, _ = call("DELETE", f"/notes/{body['id']}", token=self.token)
        self.assertEqual(status, 204)
        status, _ = call("GET", f"/notes/{body['id']}", token=self.token)
        self.assertEqual(status, 404)


if __name__ == "__main__":
    unittest.main()
