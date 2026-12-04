"""Wallet API - runs behind the company API gateway.

The gateway authenticates every request and passes the caller's id in the X-User-Id header;
this service is not reachable from outside the internal network.

Run with:  python app.py
"""
import json
import logging
import sys
from socketserver import ThreadingMixIn
from wsgiref.simple_server import WSGIServer, make_server

import db
import wallet

log = logging.getLogger("wallet")


class ThreadingWSGIServer(ThreadingMixIn, WSGIServer):
    daemon_threads = True


def _respond(start_response, status, payload):
    body = json.dumps(payload).encode("utf-8")
    start_response(status, [("Content-Type", "application/json"), ("Content-Length", str(len(body)))])
    return [body]


def _body(environ):
    length = int(environ.get("CONTENT_LENGTH") or 0)
    raw = environ["wsgi.input"].read(length) if length > 0 else b"{}"
    try:
        data = json.loads(raw or b"{}")
    except ValueError:
        raise wallet.WalletError("400 Bad Request", "body must be JSON")
    if not isinstance(data, dict):
        raise wallet.WalletError("400 Bad Request", "body must be a JSON object")
    return data


def _dispatch(environ):
    try:
        user_id = int(environ["HTTP_X_USER_ID"])
    except (KeyError, ValueError):
        raise wallet.WalletError("401 Unauthorized", "missing X-User-Id")
    method, path = environ["REQUEST_METHOD"], environ.get("PATH_INFO", "")
    if (method, path) == ("GET", "/balance"):
        return {"balance": wallet.get_balance(user_id)}
    if (method, path) == ("POST", "/redeem"):
        return {"balance": wallet.redeem_coupon(user_id, str(_body(environ).get("code", "")))}
    if (method, path) == ("POST", "/withdraw"):
        return {"balance": wallet.withdraw(user_id, _body(environ).get("amount"))}
    if (method, path) == ("POST", "/transfer"):
        data = _body(environ)
        try:
            to_user = int(data.get("to"))
        except (TypeError, ValueError):
            raise wallet.WalletError("400 Bad Request", "to must be a user id")
        return {"balance": wallet.transfer(user_id, to_user, data.get("amount"))}
    raise wallet.WalletError("404 Not Found", "no such route")


def application(environ, start_response):
    try:
        return _respond(start_response, "200 OK", _dispatch(environ))
    except wallet.WalletError as exc:
        return _respond(start_response, exc.status, {"error": exc.message})
    except Exception:
        log.exception("unhandled error")
        return _respond(start_response, "500 Internal Server Error", {"error": "internal error"})


def main(port=8080):
    logging.basicConfig(level=logging.INFO)
    try:
        db.init_db()
        with make_server("127.0.0.1", port, application, server_class=ThreadingWSGIServer) as server:
            log.info("wallet api on 127.0.0.1:%s", port)
            server.serve_forever()
    except KeyboardInterrupt:
        pass
    except Exception:
        log.exception("wallet api stopped")
        sys.exit(1)


if __name__ == "__main__":
    main()
