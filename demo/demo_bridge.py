"""Tarayıcı içi demo köprüsü: FastAPI uygulamasını Pyodide'de, iş parçacığı kullanmadan çalıştırır."""
import json
import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path

os.environ["DATABASE_URL"] = "sqlite:////tmp/izmir_demo.db"
os.environ["UPLOAD_DIR"] = "/tmp/uploads"
os.environ.setdefault("SECRET_KEY", "tarayici-ici-demo-anahtari-" + os.urandom(8).hex())
Path("/home/pyodide/proj/frontend").mkdir(parents=True, exist_ok=True)
Path("/home/pyodide/proj/frontend/index.html").write_text("demo")

import hashlib  # noqa: E402

if not hasattr(hashlib, "pbkdf2_hmac"):  # Pyodide'de OpenSSL yok: saf Python PBKDF2-HMAC-SHA256
    def _pbkdf2_hmac(name, password, salt, iterations, dklen=None):
        h = getattr(hashlib, name)
        block = h().block_size
        key = password if len(password) <= block else h(password).digest()
        key = key.ljust(block, b"\0")
        inner, outer = h(), h()
        inner.update(bytes(x ^ 0x36 for x in key))
        outer.update(bytes(x ^ 0x5C for x in key))

        def prf(msg):
            i, o = inner.copy(), outer.copy()
            i.update(msg)
            o.update(i.digest())
            return o.digest()

        size = h().digest_size
        dklen = dklen or size
        out = b""
        n = 1
        while len(out) < dklen:
            u = prf(salt + n.to_bytes(4, "big"))
            acc = int.from_bytes(u, "big")
            for _ in range(iterations - 1):
                u = prf(u)
                acc ^= int.from_bytes(u, "big")
            out += acc.to_bytes(size, "big")
            n += 1
        return out[:dklen]

    hashlib.pbkdf2_hmac = _pbkdf2_hmac

from app import security  # noqa: E402

security._PBKDF2_ITERATIONS = 2_000  # demo: tarayıcıda hızlı açılış için

import seed  # noqa: E402

seed.main()

from app.main import app  # noqa: E402
from starlette.middleware.base import BaseHTTPMiddleware  # noqa: E402

app.user_middleware = [mw for mw in app.user_middleware if mw.cls is not BaseHTTPMiddleware]


async def _run_direct(func, *args, **kwargs):
    return func(*args, **kwargs)


@asynccontextmanager
async def _cm_direct(cm):
    with cm as value:
        yield value


for name, mod in list(sys.modules.items()):
    if name.split(".")[0] in ("fastapi", "starlette") and mod is not None:
        if hasattr(mod, "run_in_threadpool"):
            mod.run_in_threadpool = _run_direct
        if hasattr(mod, "contextmanager_in_threadpool"):
            mod.contextmanager_in_threadpool = _cm_direct


async def handle(method, path, query, headers_json, body):
    body = bytes(body.to_py()) if hasattr(body, "to_py") else bytes(body or b"")
    headers = json.loads(headers_json)
    scope = {
        "type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": method, "scheme": "https",
        "path": path, "raw_path": path.encode(), "query_string": query.encode(), "root_path": "",
        "headers": [(k.lower().encode("latin-1"), v.encode("latin-1")) for k, v in headers],
        "client": ("127.0.0.1", 0), "server": ("demo", 443),
    }
    state = {"sent": False}

    async def receive():
        if not state["sent"]:
            state["sent"] = True
            return {"type": "http.request", "body": body, "more_body": False}
        return {"type": "http.disconnect"}

    out = {"status": 500, "headers": [], "body": bytearray()}

    async def send(msg):
        if msg["type"] == "http.response.start":
            out["status"] = msg["status"]
            out["headers"] = [(k.decode("latin-1"), v.decode("latin-1")) for k, v in msg.get("headers", [])]
        elif msg["type"] == "http.response.body":
            out["body"] += msg.get("body", b"")

    await app(scope, receive, send)
    return [out["status"], json.dumps(out["headers"]), bytes(out["body"])]
