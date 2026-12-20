"""Live ESCI prediction demo: a small local web server (standard library only, no extra packages).

    python app/server.py            ->  http://127.0.0.1:8501

GET  /           the page (app/index.html)
GET  /examples   one-click validation examples (app/examples.json, written by app/verify_demo.py)
POST /predict    {"query", "title", "brand", "bullet"} -> predictions of FULL-EXP6 and FULL-EXP1
"""
import argparse
import json
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from esci_demo import LABEL_NAMES, Predictor  # noqa: E402

MAX_FIELD = 20_000  # characters; keeps a pasted page from tying up the server


class Handler(BaseHTTPRequestHandler):
    predictor = None

    def _send(self, status, body, kind="application/json; charset=utf-8"):
        data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self._send(200, (HERE / "index.html").read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/examples":
            path = HERE / "examples.json"
            self._send(200, json.loads(path.read_text(encoding="utf-8")) if path.exists() else [])
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/predict":
            return self._send(404, {"error": "not found"})
        try:
            length = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(min(length, 8 * MAX_FIELD)).decode("utf-8"))
            fields = {k: str(body.get(k, ""))[:MAX_FIELD] for k in ("query", "title", "brand", "bullet")}
            t0 = time.perf_counter()
            result = self.predictor.explain(**fields)
            result["milliseconds"] = round((time.perf_counter() - t0) * 1000, 1)
            result["label_names"] = LABEL_NAMES
            self._send(200, result)
        except ValueError as exc:
            self._send(400, {"error": str(exc)})

    def log_message(self, fmt, *args):
        sys.stderr.write("%s %s\n" % (self.log_date_time_string(), fmt % args))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8501)
    args = ap.parse_args()
    t0 = time.perf_counter()
    print("Model ve TF-IDF sözlükleri yükleniyor...", flush=True)
    Handler.predictor = Predictor()
    print(f"Hazır ({time.perf_counter() - t0:.1f} s): http://127.0.0.1:{args.port}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", args.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
