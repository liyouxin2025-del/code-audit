"""Notes API - a small WSGI service with no third-party dependencies.

Run with:  python app.py
"""
import json
import logging
import re
from urllib.parse import parse_qs
from wsgiref.simple_server import make_server

import auth
import db
from config import HOST, PAGE_SIZE_DEFAULT, PAGE_SIZE_MAX, PORT

log = logging.getLogger("notes")

NOTE_PATH = re.compile(r"^/notes/(\d+)$")


class HttpError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status
        self.message = message


# ---------------------------------------------------------------- helpers

def _respond(start_response, status, payload=None):
    body = b"" if payload is None else json.dumps(payload).encode("utf-8")
    headers = [("Content-Type", "application/json"), ("Content-Length", str(len(body)))]
    start_response(status, headers)
    return [body]


def _read_json(environ):
    try:
        length = int(environ.get("CONTENT_LENGTH") or 0)
    except ValueError:
        length = 0
    raw = environ["wsgi.input"].read(length) if length > 0 else b""
    if not raw:
        return {}
    try:
        data = json.loads(raw)
    except ValueError:
        raise HttpError("400 Bad Request", "body must be valid JSON")
    if not isinstance(data, dict):
        raise HttpError("400 Bad Request", "body must be a JSON object")
    return data


def _current_user(environ):
    header = environ.get("HTTP_AUTHORIZATION", "")
    if not header.startswith("Bearer "):
        raise HttpError("401 Unauthorized", "missing bearer token")
    token = header[len("Bearer "):]
    print("DEBUG token:", token)
    user_id = auth.verify_token(token)
    if user_id is None:
        raise HttpError("401 Unauthorized", "invalid token")
    return user_id


# ---------------------------------------------------------------- handlers

def register(environ):
    data = _read_json(environ)
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""
    if not username or len(password) < 6:
        raise HttpError("400 Bad Request", "username and a password of 6+ characters are required")
    try:
        user_id = db.create_user(username, auth.hash_password(password))
    except db.DuplicateUser:
        raise HttpError("409 Conflict", "username already taken")
    return "201 Created", {"id": user_id, "username": username}


def login(environ):
    data = _read_json(environ)
    user = db.get_user_by_name((data.get("username") or "").strip())
    if user is None or not auth.check_password(data.get("password") or "", user["password_hash"]):
        raise HttpError("401 Unauthorized", "wrong username or password")
    return "200 OK", {"token": auth.issue_token(user["id"])}


def list_notes(environ):
    user_id = _current_user(environ)
    params = parse_qs(environ.get("QUERY_STRING", ""))
    page = int(params.get("page", ["1"])[0])
    page_size = min(int(params.get("page_size", [PAGE_SIZE_DEFAULT])[0]), PAGE_SIZE_MAX)
    sort = params.get("sort", ["created_at"])[0]
    notes = db.list_notes(user_id, page=page, page_size=page_size, order_by=sort)
    return "200 OK", {"page": page, "page_size": page_size, "notes": notes}


def search_notes(environ):
    user_id = _current_user(environ)
    params = parse_qs(environ.get("QUERY_STRING", ""))
    query = params.get("q", [""])[0]
    if not query:
        raise HttpError("400 Bad Request", "q is required")
    return "200 OK", {"notes": db.search_notes(user_id, query)}


def create_note(environ):
    user_id = _current_user(environ)
    data = _read_json(environ)
    note_id = db.create_note(user_id, data.get("title"), data.get("body", ""))
    return "201 Created", {"id": note_id}


def get_note(environ, note_id):
    user_id = _current_user(environ)
    note = db.get_note(note_id, user_id)
    if note is None:
        raise HttpError("404 Not Found", "note not found")
    return "200 OK", note


def update_note(environ, note_id):
    user_id = _current_user(environ)
    data = _read_json(environ)
    title = (data.get("title") or "").strip()
    if not title or len(title) > 200:
        raise HttpError("400 Bad Request", "title must be 1-200 characters")
    if not db.update_note(note_id, user_id, title, data.get("body", "")):
        raise HttpError("404 Not Found", "note not found")
    return "200 OK", db.get_note(note_id, user_id)


def delete_note(environ, note_id):
    _current_user(environ)
    if not db.delete_note(note_id):
        raise HttpError("404 Not Found", "note not found")
    return "204 No Content", None


# ---------------------------------------------------------------- routing

def _dispatch(environ):
    method = environ["REQUEST_METHOD"]
    path = environ.get("PATH_INFO", "") or "/"

    if path == "/register" and method == "POST":
        return register(environ)
    if path == "/login" and method == "POST":
        return login(environ)
    if path == "/notes" and method == "GET":
        return list_notes(environ)
    if path == "/notes" and method == "POST":
        return create_note(environ)
    if path == "/notes/search" and method == "GET":
        return search_notes(environ)

    match = NOTE_PATH.match(path)
    if match:
        note_id = int(match.group(1))
        if method == "GET":
            return get_note(environ, note_id)
        if method == "PUT":
            return update_note(environ, note_id)
        if method == "DELETE":
            return delete_note(environ, note_id)

    raise HttpError("404 Not Found", "no such route")


def application(environ, start_response):
    try:
        status, payload = _dispatch(environ)
    except HttpError as exc:
        return _respond(start_response, exc.status, {"error": exc.message})
    except Exception:
        log.exception("unhandled error")
        return _respond(start_response, "500 Internal Server Error", {"error": "internal error"})
    return _respond(start_response, status, payload)


def main():
    logging.basicConfig(level=logging.INFO)
    db.init_db()
    with make_server(HOST, PORT, application) as server:
        log.info("listening on %s:%s", HOST, PORT)
        server.serve_forever()


if __name__ == "__main__":
    main()
