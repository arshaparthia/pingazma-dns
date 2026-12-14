"""Loopback-only interface for the DNS comparison tool."""
from collections import deque
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files
import json
import math
import threading
import traceback
from types import SimpleNamespace
import webbrowser

import ping

UI = files("ui")
ASSETS = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
    "/illustration.svg": ("illustration.svg", "image/svg+xml"),
    "/icon.svg": ("icon.svg", "image/svg+xml"),
    "/Vazir.woff2": ("Vazir.woff2", "font/woff2"),
    "/OFL.txt": ("OFL.txt", "text/plain; charset=utf-8"),
}


def endpoint(row):
    return {"ip": row.ip, "provider": row.provider, "current": row.current}


def catalog():
    system = ping.system_dns()
    ipv6 = ping.has_ipv6_route()
    # List primary addresses together, then secondary addresses and IPv6.
    priority = ["Cloudflare", "Google", "Shecan", "Quad9 Secure", "AdGuard Default", "Begzar"]
    providers = dict.fromkeys(priority + list(ping.SERVICES))
    groups = [ping.SERVICES[name].split() for name in providers]
    ips = [ping.address(group[i]) for i in range(max(map(len, groups)))
           for group in groups if i < len(group) and (ipv6 or ":" not in group[i])]
    ips.extend(sorted(system - set(ips)))
    return {"servers": [endpoint(ping.make_row(ip, system, 1)) for ip in ips],
            "ipv6": ipv6, "domains": ping.DOMAINS}


def addresses(data):
    ips = data.get("ips")
    if not isinstance(ips, list) or not 1 <= len(ips) <= 128:
        raise ValueError("بین ۱ تا ۱۲۸ نشانی انتخاب کنید.")
    result = {}
    for value in ips:
        try:
            if not isinstance(value, str) or len(value) > 100:
                raise ValueError
            ip = ping.address(value)
        except ValueError:
            raise ValueError("یک نشانی معتبر ⁦IPv4⁩ یا ⁦IPv6⁩ وارد کنید.") from None
        result[ip] = None
    return list(result)


def metrics(row, ping_done):
    def ms(value):
        return round(value, 2) if math.isfinite(value) else None

    return {"median": ms(row.median), "p95": ms(row.p95), "ping": ms(row.ping),
            "pingDone": ping_done, "replies": len(row.pings), "valid": len(row.times),
            "total": row.total, "eligible": row.eligible, "note": ping.reason(row)}


class Session:
    """Only completed measurements are published. History lives in this process."""

    def __init__(self):
        self.lock = threading.Lock()
        self.stop = threading.Event()
        self.state = {"status": "idle"}
        self.history = deque(maxlen=10)
        self.sequence = 0

    def start(self, data):
        ips = addresses(data)
        rounds, timeout, icmp = data.get("rounds"), data.get("timeout"), data.get("icmp")
        if (type(rounds) is not int or not 1 <= rounds <= 50 or
                type(timeout) not in (int, float) or not 0.1 <= timeout <= 15 or
                type(icmp) is not bool):
            raise ValueError("تعداد دورها یا مهلت پاسخ معتبر نیست.")
        with self.lock:
            if self.state["status"] in ("running", "stopping"):
                raise ValueError("یک تست در حال اجراست.")
            self.sequence += 1
            self.stop.clear()
            self.state = {
                "id": self.sequence, "status": "running", "phase": "DNS", "done": 0,
                "rounds": rounds, "timeout": timeout, "icmp": icmp,
                "servers": [endpoint(ping.make_row(ip, set(), rounds)) for ip in ips],
                "metrics": {},
            }
            threading.Thread(target=self.measure, args=(ips, rounds, timeout, icmp),
                             daemon=True).start()

    def cancel(self):
        with self.lock:
            if self.state["status"] == "running":
                self.state["status"] = "stopping"
                self.stop.set()

    def progress(self, phase, row):
        with self.lock:
            self.state["phase"] = phase
            self.state["done"] += 1
            self.state["metrics"][row.ip] = metrics(row, phase == "Ping")

    def measure(self, ips, rounds, timeout, icmp):
        try:
            system = ping.system_dns()
            rows = [ping.make_row(ip, system, rounds) for ip in ips]
            with self.lock:
                self.state["servers"] = [endpoint(row) for row in rows]
            ping.run_tests(rows, rounds, timeout, icmp, self.progress, self.stop)
            with self.lock:
                if self.stop.is_set():
                    self.state = {"status": "cancelled"}
                    return
                best, fastest = ping.winners(rows)
                now = datetime.now().astimezone()
                self.state.update(status="complete", date=now.isoformat(),
                                  servers=[endpoint(row) for row in rows],
                                  best=best.ip if best else None,
                                  fastest=fastest.ip if fastest else None,
                                  comparable=ping.ping_comparable(rows))
                self.history.appendleft((self.state, rows, now))
        except Exception:
            traceback.print_exc()
            with self.lock:
                self.state = {"status": "failed"}

    def snapshot(self):
        with self.lock:
            return dict(self.state, metrics=self.state.get("metrics", {}).copy())

    def results(self):
        with self.lock:
            return [state for state, _, _ in self.history]

    def report(self, path):
        with self.lock:
            saved = next((entry for entry in self.history if path == f"/report/{entry[0]['id']}"), None)
        if saved:
            state, rows, now = saved
            args = SimpleNamespace(no_ping=not state["icmp"], timeout=state["timeout"])
            return now.strftime("dns_report_%Y%m%d_%H%M%S.html"), ping.report(rows, args, now)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def local(self):
        host = "127.0.0.1:" + str(self.server.server_port)
        return self.headers.get("Host") == host and self.headers.get("Origin", "http://" + host) == "http://" + host

    def send(self, body, mime="application/json; charset=utf-8", code=200, filename=None):
        if not isinstance(body, bytes):
            body = json.dumps(body, ensure_ascii=False, allow_nan=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; object-src 'none'; "
                         "frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        if filename:
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if not self.local():
            return self.send_error(403)
        session = self.server.session
        if self.path in ASSETS:
            name, mime = ASSETS[self.path]
            return self.send((UI / name).read_bytes(), mime)
        if self.path == "/api/catalog":
            return self.send(catalog())
        if self.path == "/api/state":
            return self.send(session.snapshot())
        if self.path == "/api/history":
            return self.send(session.results())
        if self.path.startswith("/report/"):
            download = session.report(self.path)
            if download:
                name, body = download
                return self.send(body.encode("utf-8"), "text/html; charset=utf-8", filename=name)
        self.send_error(404)

    def do_POST(self):
        if not self.local() or self.headers.get("Content-Type") != "application/json":
            return self.send_error(403)
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 16384:
                return self.send_error(400)
            data = json.loads(self.rfile.read(length))
            if not isinstance(data, dict):
                return self.send_error(400)
            session = self.server.session
            if self.path == "/api/check":
                return self.send([endpoint(ping.make_row(ip, set(), 1)) for ip in addresses(data)])
            if self.path == "/api/start":
                session.start(data)
            elif self.path == "/api/cancel":
                session.cancel()
            else:
                return self.send_error(404)
            return self.send(session.snapshot())
        except (ValueError, RecursionError) as error:
            return self.send({"error": str(error)}, code=400)


def serve(open_browser=True):
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        server.session = Session()
        url = f"http://127.0.0.1:{server.server_port}/"
        print(f"PingAzma: {url}\nKeep this window open. Press Ctrl+C to stop.", flush=True)
        if open_browser:
            threading.Thread(target=webbrowser.open, args=(url,), daemon=True).start()
        try:
            server.serve_forever()
        finally:
            server.session.cancel()
