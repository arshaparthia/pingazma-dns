#!/usr/bin/env python3
"""PingAzma compares DNS resolvers from this connection. Python 3.9+, standard library only."""
import argparse
import base64
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from datetime import datetime
from html import escape
from importlib.resources import files
import ipaddress
import math
import os
from pathlib import Path
import random
import re
import secrets
import shutil
import socket
import statistics
import struct
import subprocess
import sys
import time
import webbrowser

# Public endpoints only. Edit this list or add addresses with --add / --file.
# Some services filter or redirect queries. Compare their policies before switching.
SERVICES = {
    # https://developers.cloudflare.com/1.1.1.1/ip-addresses/
    "Cloudflare": "1.1.1.1 1.0.0.1 2606:4700:4700::1111 2606:4700:4700::1001",
    "Cloudflare Security": "1.1.1.2 1.0.0.2 2606:4700:4700::1112 2606:4700:4700::1002",
    # https://developers.google.com/speed/public-dns/docs/using
    "Google": "8.8.8.8 8.8.4.4 2001:4860:4860::8888 2001:4860:4860::8844",
    # https://docs.quad9.net/services/
    "Quad9 Secure": "9.9.9.9 149.112.112.112 2620:fe::fe 2620:fe::9",
    "Quad9 Open": "9.9.9.10 149.112.112.10 2620:fe::10 2620:fe::fe:10",
    # https://adguard-dns.io/kb/general/dns-providers/
    "AdGuard Default": "94.140.14.14 94.140.15.15 2a10:50c0::ad1:ff 2a10:50c0::ad2:ff",
    "AdGuard Open": "94.140.14.140 94.140.14.141 2a10:50c0::1:ff 2a10:50c0::2:ff",
    # https://www.opendns.com/setupguide/
    "OpenDNS": "208.67.222.222 208.67.220.220 2620:119:35::35 2620:119:53::53",
    # https://dns.yandex.com/
    "Yandex Basic": "77.88.8.8 77.88.8.1 2a02:6b8::feed:ff 2a02:6b8:0:1::feed:ff",
    "Yandex Safe": "77.88.8.88 77.88.8.2 2a02:6b8::feed:bad 2a02:6b8:0:1::feed:bad",
    # https://docs.controld.com/docs/free-dns
    "Control D Open": "76.76.2.0 76.76.10.0 2606:1a40:: 2606:1a40:1::",
    "Control D Malware": "76.76.2.1 76.76.10.1 2606:1a40::1 2606:1a40:1::1",
    # https://dns.watch/  and  https://dns.sb/
    "DNS.WATCH": "84.200.69.80 84.200.70.40 2001:1608:10:25::1c04:b12f 2001:1608:10:25::9249:d69b",
    "DNS.SB": "185.222.222.222 45.11.45.11 2a09:: 2a11::",
    # https://dnsforge.de/
    "dnsforge Normal": ("49.12.67.122 91.99.154.175 176.9.93.198 176.9.1.117 "
                        "2a01:4f8:c013:29d::122 2a01:4f8:c010:8c35::175 "
                        "2a01:4f8:151:34aa::198 2a01:4f8:141:316d::117"),
    # https://shecan.ir/  and  https://begzar.ir/
    "Shecan": "178.22.122.100 185.51.200.2",
    "Begzar": "185.55.226.26 185.55.225.25 185.55.224.24",
}
DOMAINS = ("example.com", "iana.org", "www.python.org", "www.wikipedia.org",
           "www.w3.org", "github.com")
PORT = 53
WORKERS = 12


def address(value):
    """Only numeric unicast addresses, including scoped IPv6 system resolvers."""
    base, sep, zone = value.partition("%")
    ip = ipaddress.ip_address(base)
    if ip.is_multicast or ip.is_unspecified or str(ip) == "255.255.255.255":
        raise ValueError(f"Expected a unicast DNS address: {value}")
    if sep and (ip.version != 6 or not re.fullmatch(r"[a-zA-Z0-9_.-]+", zone)):
        raise ValueError(f"Invalid interface name: {value}")
    return str(ip) + sep + zone


def system_dns():
    found = set()
    if sys.platform == "darwin" or os.name == "nt":
        command = (["/usr/sbin/scutil", "--dns"] if sys.platform == "darwin" else
                   ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
                    "Get-DnsClientServerAddress | ForEach-Object { $_.ServerAddresses }"])
        try:
            output = subprocess.run(command, capture_output=True, timeout=5).stdout.decode(errors="ignore")
            for line in output.splitlines():
                if sys.platform == "darwin" and "nameserver[" not in line:
                    continue
                try:
                    found.add(address(line.partition(" : ")[2].strip() if os.name != "nt" else line.strip()))
                except ValueError:
                    pass
        except (OSError, subprocess.TimeoutExpired):
            pass
    if not found and os.name != "nt":
        try:
            for line in Path("/etc/resolv.conf").read_text(errors="ignore").splitlines():
                parts = line.split()
                if len(parts) >= 2 and parts[0] == "nameserver":
                    try:
                        found.add(address(parts[1]))
                    except ValueError:
                        pass
        except OSError:
            pass
    return found


def family(ip):
    return socket.AF_INET6 if ":" in ip else socket.AF_INET


def has_ipv6_route():
    # A UDP connect only checks local routing. It sends no datagram here.
    try:
        with socket.socket(socket.AF_INET6, socket.SOCK_DGRAM) as sock:
            sock.connect(("2606:4700:4700::1111", PORT))
            return True
    except OSError:
        return False


class BadReply(ValueError):
    pass


def read_name(data, offset):
    """Decode a DNS name while bounding compression pointers and label lengths."""
    labels = []
    end = None
    size = 1
    visited = set()
    while offset < len(data) and offset not in visited:
        visited.add(offset)
        length = data[offset]
        offset += 1
        if length == 0:
            return b".".join(labels).lower(), end or offset
        if length & 0xC0 == 0xC0 and offset < len(data):
            end = end or offset + 1
            offset = ((length & 63) << 8) | data[offset]
            if len(visited) > 160:
                break
        elif length <= 63 and offset + length <= len(data):
            size += 1 + length
            label = data[offset:offset + length]
            if size > 255 or b"." in label:
                break
            labels.append(label)
            offset += length
        else:
            break
    raise BadReply("malformed")


def parse_reply(data, txid, domain, negative=False):
    """Return a set of public A records, or None for a truncated UDP reply."""
    ident, flags, questions, answers, _, _ = struct.unpack_from("!6H", data)
    if ident != txid or flags & 0xF800 != 0x8000 or questions != 1:
        raise BadReply("mismatch")
    name, offset = read_name(data, 12)
    if name != domain.encode("ascii") or struct.unpack_from("!HH", data, offset) != (1, 1):
        raise BadReply("mismatch")
    offset += 4
    if flags & 0x0200:
        return None
    code = flags & 15
    if negative:
        if code != 3 or answers:
            raise BadReply("control")
        return set()
    if code:
        raise BadReply({2: "servfail", 3: "nxdomain", 5: "refused"}.get(code, "dns-error"))
    aliases, records = {}, {}
    for _ in range(answers):
        owner, offset = read_name(data, offset)
        kind, cls, _, length = struct.unpack_from("!HHIH", data, offset)
        offset += 10
        end = offset + length
        if end > len(data):
            raise BadReply("malformed")
        if cls == 1 and kind == 5:
            alias, stop = read_name(data, offset)
            if stop != end:
                raise BadReply("malformed")
            aliases[owner] = alias
        elif cls == 1 and kind == 1 and length == 4:
            records.setdefault(owner, set()).add(ipaddress.IPv4Address(data[offset:end]))
        offset = end
    for _ in range(len(aliases) + 1):
        if name not in aliases:
            break
        name = aliases[name]
    else:
        raise BadReply("malformed")
    ips = records.get(name)
    if not ips:
        raise BadReply("no-address")
    if any(not ip.is_global or ip.is_multicast or ip.is_reserved for ip in ips):
        raise BadReply("non-public")
    return ips


def set_remaining(sock, deadline):
    remaining = deadline - time.perf_counter()
    if remaining <= 0:
        raise socket.timeout()
    sock.settimeout(remaining)


def read_exact(sock, count, deadline):
    data = bytearray()
    while len(data) < count:
        set_remaining(sock, deadline)
        block = sock.recv(count - len(data))
        if not block:
            raise BadReply("malformed")
        data.extend(block)
    return bytes(data)


def query(ip, domain, timeout, negative=False):
    txid = secrets.randbits(16)
    labels = b"".join(bytes([len(part)]) + part.encode("ascii") for part in domain.split("."))
    request = struct.pack("!6H", txid, 0x0100, 1, 0, 0, 0) + labels + b"\x00\x00\x01\x00\x01"
    with socket.socket(family(ip), socket.SOCK_DGRAM) as sock:
        sock.settimeout(timeout)
        sock.connect((ip, PORT))  # restrict incoming datagrams to this IP and port
        start = time.perf_counter()
        deadline = start + timeout
        sock.send(request)
        set_remaining(sock, deadline)
        data = sock.recv(65535)
        received = time.perf_counter()
    result = parse_reply(data, txid, domain, negative)
    if result is None:  # TC bit: measure the TCP retry as part of the same lookup
        with socket.socket(family(ip), socket.SOCK_STREAM) as sock:
            set_remaining(sock, deadline)
            sock.connect((ip, PORT))
            set_remaining(sock, deadline)
            sock.sendall(struct.pack("!H", len(request)) + request)
            size = struct.unpack("!H", read_exact(sock, 2, deadline))[0]
            data = read_exact(sock, size, deadline)
            received = time.perf_counter()
        result = parse_reply(data, txid, domain, negative)
        if result is None:
            raise BadReply("truncated")
    return (received - start) * 1000, result


def ping_times(ip):
    """Three separate ICMP replies. Missing ICMP is never a DNS failure."""
    windows = os.name == "nt"
    v6 = ":" in ip
    tool = "ping6" if v6 and sys.platform == "darwin" else "ping"
    binary = shutil.which(tool)
    if not binary:
        return []
    if windows:
        cmd = [binary, "-6" if v6 else "-4", "-n", "3", "-w", "1100", ip]
    else:
        cmd = [binary] + (["-6"] if v6 and tool == "ping" else []) + ["-n", "-c", "3", ip]
    try:
        log = subprocess.run(cmd, capture_output=True, timeout=5.5,
                             env=dict(os.environ, LC_ALL="C")).stdout
    except subprocess.TimeoutExpired as exc:
        log = exc.stdout or b""
    except OSError:
        return []
    samples = []
    for line in log.decode("ascii", "ignore").splitlines():
        if windows and line.lower().count("ms") != 1:  # skip the min/max/avg summary
            continue
        pattern = r"([=<])\s*([0-9.]+)\s*ms" if windows else r"time\s*([=<])\s*([0-9.]+)\s*ms"
        match = re.search(pattern, line, re.I)
        if match:
            samples.append(0.5 if match[1] == "<" else float(match[2]))
    return samples[:3]


@dataclass
class Result:
    ip: str
    provider: str
    current: bool
    total: int
    times: list = field(default_factory=list)
    errors: Counter = field(default_factory=Counter)
    pings: list = field(default_factory=list)
    check: str = "unchecked"

    @property
    def median(self):
        return statistics.median(self.times) if self.times else math.inf

    @property
    def p95(self):
        return sorted(self.times)[math.ceil(0.95 * len(self.times)) - 1] if self.times else math.inf

    @property
    def ping(self):
        return statistics.median(self.pings) if self.pings else math.inf

    @property
    def eligible(self):
        return self.check == "passed" and len(self.times) >= 0.9 * self.total

    def sort_key(self):
        return not self.eligible, -len(self.times), self.median, self.p95, self.ip


def attempt(ip, domain, timeout, negative=False):
    try:
        return query(ip, domain, timeout, negative), None
    except (socket.timeout, TimeoutError):
        return None, "timeout"
    except PermissionError:
        return None, "permission"
    except OSError:
        return None, "network"
    except BadReply as exc:
        return None, str(exc)
    except (struct.error, ValueError):
        return None, "malformed"


def measure(row, rounds, timeout, stop=None):
    addresses = {}
    for _ in range(rounds):
        names = list(DOMAINS)
        random.shuffle(names)
        for domain in names:
            if stop and stop.is_set():
                return row
            answer, error = attempt(row.ip, domain, timeout)
            if error:
                row.errors[error] += 1
                # Avoid waiting through every round on an unreachable route.
                if not row.times and sum(row.errors[k] for k in ("network", "timeout", "permission")) >= 3:
                    return row
            else:
                elapsed, ips = answer
                row.times.append(elapsed)
                addresses.setdefault(domain, set()).update(ips)
            time.sleep(0.05)
    if not row.times:
        return row
    if len(addresses) >= 3 and set.intersection(*addresses.values()):
        row.check = "same-ip"
        return row
    for _ in range(2):
        if stop and stop.is_set():
            return row
        _, error = attempt(row.ip, secrets.token_hex(8) + ".invalid", timeout, True)
        row.check = error or "passed"
        if error not in ("timeout", "network"):
            break
    return row


def run_tests(rows, rounds, timeout, ping, progress=None, stop=None):
    """Run the same measurements for both the terminal and the local dashboard."""
    order = random.sample(rows, len(rows))
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        for phase in (("DNS", "Ping") if ping else ("DNS",)):
            if stop and stop.is_set():
                return
            if phase == "DNS":
                futures = {pool.submit(measure, row, rounds, timeout, stop): row for row in order}
            else:
                futures = {pool.submit(ping_times, row.ip): row for row in order}
            for n, future in enumerate(as_completed(futures), 1):
                if stop and stop.is_set():
                    for pending in futures:
                        pending.cancel()
                    return
                row = futures[future]
                result = future.result()
                if phase == "Ping":
                    row.pings = result
                if progress:
                    progress(phase, row)
                else:
                    print(f"\r{phase:<5} {n}/{len(rows)}   {row.ip:<43}", end="", flush=True)
            if not progress:
                print()
    rows.sort(key=Result.sort_key)


def fmt(ms):
    return f"{ms:.2f}" if math.isfinite(ms) else "-"


def winners(rows):
    good = [row for row in rows if row.eligible]
    best_dns = good[0] if good else None
    best_ping = min((row for row in good if len(row.pings) >= 2),
                    key=lambda row: row.ping, default=None)
    return best_dns, best_ping


def ping_comparable(rows):
    return sum(row.eligible and len(row.pings) >= 2 for row in rows) >= 2


def show_results(rows, ping):
    print("\nAll times in ms.  * = system DNS.  OK = passed and at least 90% successful.")
    print(f"{'Service':<21} {'IP':<35} {'DNS median':>10} {'P95':>9} {'Ping':>9} {'Valid':>7}  Status")
    for row in rows:
        status = "OK"
        if row.times and row.check != "passed":
            status = "check: " + row.check
        elif not row.eligible:
            status = row.errors.most_common(1)[0][0] if row.errors else row.check
        name = ("*" if row.current else " ") + row.provider
        print(f"{name:<21} {row.ip:<35} {fmt(row.median):>10} {fmt(row.p95):>9} "
              f"{fmt(row.ping):>9} {len(row.times):>3}/{row.total:<3}  {status}")
    best, fastest = winners(rows)
    if best:
        print(f"\nBest DNS: {best.ip} ({best.provider}), median {fmt(best.median)} ms, "
              f"{len(best.times)}/{best.total} valid.")
        if fastest:
            label = "Lowest ICMP ping" if ping_comparable(rows) else "Only one reliable server with enough ICMP replies"
            print(f"{label}: {fastest.ip} ({fmt(fastest.ping)} ms)")
        elif ping:
            print("No reliable ICMP measurement. DNS ranking is unaffected.")
    else:
        print("\nNo reliable DNS winner. Check connectivity, DNS restrictions or VPN, then retry.")


KNOWN = {address(ip): name for name, ips in SERVICES.items() for ip in ips.split()}


def make_row(ip, system, rounds):
    return Result(ip, KNOWN.get(ip, "System" if ip in system else "Custom"),
                  ip in system, rounds * len(DOMAINS))


def options():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--cli", action="store_true", help="run in the terminal (also used for any test flags)")
    mode.add_argument("--gui", action="store_true", help="open the Persian dashboard (default without flags)")
    mode.add_argument("--serve", action="store_true", help="start the dashboard without opening a browser")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--only", metavar="IP", nargs="+", help="test only these addresses")
    group.add_argument("--add", metavar="IP", nargs="+", help="add your own DNS addresses")
    parser.add_argument("--file", type=Path, help="additional trusted DNS addresses, one per line")
    parser.add_argument("--rounds", default=2, type=int, help="repetitions of six public names (default 2)")
    parser.add_argument("--timeout", default=1.5, type=float, help="seconds per DNS request (default 1.5)")
    parser.add_argument("--no-ping", action="store_true", help="skip ICMP")
    parser.add_argument("--ipv4", action="store_true", help="only use IPv4 DNS servers")
    parser.add_argument("--open", action="store_true", help="open the local Persian report in your browser")
    parser.add_argument("--out", type=Path, default=Path.cwd(), help="report folder (default: current folder)")
    args = parser.parse_args()
    if args.gui or args.serve or len(sys.argv) == 1:
        if len(sys.argv) > 2:
            parser.error("Choose test settings in the dashboard or use --cli")
        return args, None
    if not 1 <= args.rounds <= 50 or not 0.1 <= args.timeout <= 15:
        parser.error("Use --rounds 1..50 and --timeout 0.1..15")
    system = system_dns()
    selected = set()
    if not args.only:
        selected.update(system)
        ipv6 = not args.ipv4 and has_ipv6_route()
        selected.update(ip for ip in KNOWN if ":" not in ip or ipv6)
        if not ipv6 and not args.ipv4:
            print("No public IPv6 route detected. Skipping built-in IPv6 entries.")
    try:
        selected.update(address(ip) for ip in (args.only or args.add or []))
        if args.file:
            for line in args.file.read_text(encoding="utf-8-sig").splitlines():
                value = line.partition("#")[0].strip()
                if value:
                    selected.add(address(value))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    if args.ipv4:
        selected = {ip for ip in selected if ":" not in ip}
    if not selected:
        parser.error("No DNS addresses to test")
    rows = [make_row(ip, system, args.rounds) for ip in selected]
    return args, rows


def main():
    args, rows = options()
    if rows is None:
        from dashboard import serve
        return serve(open_browser=not args.serve)
    print(f"Testing {len(rows)} DNS addresses, up to {rows[0].total} requests each + control. "
          "No network settings will change.", flush=True)
    print("Public test names:", ", ".join(DOMAINS), flush=True)
    run_tests(rows, args.rounds, args.timeout, not args.no_ping)
    show_results(rows, not args.no_ping)
    now = datetime.now().astimezone()
    path = args.out.resolve() / now.strftime("dns_report_%Y%m%d_%H%M%S_%f.html")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("x", encoding="utf-8") as file:
            file.write(report(rows, args, now))
    except OSError as exc:
        print("Could not save report:", exc, file=sys.stderr)
        return 1
    print(f"\nPersian report: {path}")
    if args.open:
        webbrowser.open(path.as_uri())
    return 0 if any(row.eligible for row in rows) else 2


REASONS = {
    "timeout": "پایان مهلت پاسخ", "permission": "نداشتن مجوز شبکه", "network": "خطای اتصال",
    "non-public": "نشانی غیرعمومی", "no-address": "بدون نشانی معتبر", "refused": "رد درخواست",
    "nxdomain": "پیدا نشدن دامنه", "servfail": "خطای سرور", "dns-error": "خطای سرویس",
    "malformed": "پاسخ ناقص یا نامعتبر", "truncated": "پاسخ ناقص", "mismatch": "پاسخ نامرتبط",
    "same-ip": "نشانی یکسان برای دامنه‌های متفاوت", "control": "پاسخ نادرست به نام ناموجود",
}


def ltr(value):
    return "\u2066" + escape(str(value)) + "\u2069"


def fa(value):
    return str(value).translate(str.maketrans("0123456789.", "۰۱۲۳۴۵۶۷۸۹٫"))


def reason(row):
    notes = []
    if row.check not in ("passed", "unchecked"):
        notes.append("کنترل ناموفق، " + REASONS.get(row.check, "پاسخ مشکوک"))
    for label, count in row.errors.most_common():
        notes.append(f"{fa(count)} بار {REASONS.get(label, 'پاسخ نامعتبر')}")
    if len(row.times) + sum(row.errors.values()) < row.total:
        notes.append("توقف زودهنگام پس از سه خطای ارتباطی")
    return "، ".join(notes) or "همهٔ پاسخ‌ها معتبر بودند"


def millis(value):
    return fa(fmt(value)) if math.isfinite(value) else "—"


def report_font():
    try:
        assets = files("ui")
        font = base64.b64encode((assets / "Vazir.woff2").read_bytes()).decode("ascii")
        license_text = (assets / "OFL.txt").read_text(encoding="utf-8")
    except (OSError, ImportError):  # Keep standalone CLI copies usable.
        return ""
    return (f"/* {license_text} */\n@font-face{{font-family:Vazir;font-weight:100 900;"
            f"src:url(data:font/woff2;base64,{font}) format('woff2')}}")


def report(rows, args, now):
    best, fastest = winners(rows)
    reliable = [r for r in rows if r.eligible]
    others = [r for r in rows if not r.eligible]
    largest = max((r.median for r in reliable), default=1) or 1

    def summary(title, row, attr, empty):
        if not row:
            return f'<section><h2>{title}</h2><p>{empty}</p></section>'
        return f"""<section><h2>{title}</h2>
          <strong>{millis(getattr(row, attr))}</strong> میلی‌ثانیه
          <div class="name">{ltr(row.provider)}{' · فعلی' if row.current else ''}</div>
          <code>{ltr(row.ip)}</code></section>"""

    def table(group):
        if not group:
            return ""
        lines = []
        for n, r in enumerate(group, 1):
            tag = '<small>فعلی</small>' if r.current else ''
            width = 100 * r.median / largest if r.eligible else 0
            bar = f'<i style="width:{width:.2f}%"></i>' if r.eligible else ''
            rank = fa(n) if r.eligible else '—'
            ping = "" if args.no_ping else f'<td>{millis(r.ping)}<sub>{fa(len(r.pings))} از ۳</sub></td>'
            lines.append(f"""<tr><td>{rank}</td>
                <td class="who">{tag}{ltr(r.provider)}<code>{ltr(r.ip)}</code></td>
                <td class="med">{millis(r.median)}{bar}</td><td>{millis(r.p95)}</td>
                <td>{fa(len(r.times))} از {fa(r.total)}</td>{ping}<td class="why">{reason(r)}</td></tr>""")
        ping_label = "" if args.no_ping else "<th>پینگ</th>"
        return f"""<div class="wrap"><table><thead><tr><th>رتبه</th><th>سرویس و نشانی</th>
            <th>میانهٔ زمان پاسخ</th><th>صدک ۹۵</th><th>پاسخ معتبر</th>{ping_label}<th>توضیحات</th>
            </tr></thead><tbody>{''.join(lines)}</tbody></table></div>"""

    cards = summary("بهترین سرویس در این آزمون", best, "median", "هیچ سروری شرایط پیشنهاد را نداشت.")
    if not args.no_ping:
        title = "کمترین پینگ بین گزینه‌های معتبر" if ping_comparable(rows) else "پینگ"
        if fastest and not ping_comparable(rows):
            title = "پینگ تنها گزینهٔ دارای دادهٔ کافی"
        cards += summary(title, fastest, "ping", "دادهٔ کافی برای مقایسهٔ پینگ وجود ندارد.")
    tips = []
    current = next((r for r in reliable if r.current), None)
    if not best:
        tips.append("اتصال و محدودیت‌های شبکه را بررسی کنید و آزمون را دوباره اجرا کنید. در این اجرا پیشنهادی برای تغییر تنظیمات نداریم.")
    elif best.current:
        tips.append("این نشانی در تنظیمات فعلی دستگاه هم دیده می‌شود.")
    elif current and current.median > best.median:
        change = millis(current.median - best.median)
        tips.append(f"میانهٔ زمان پاسخ گزینهٔ اول {change} میلی‌ثانیه کمتر از بهترین نشانی فعلی دستگاه، {ltr(current.ip)}، بود.")
    elif current and len(best.times) > len(current.times):
        tips.append("گزینهٔ اول به دلیل تعداد پاسخ‌های معتبر بیشتر، بالاتر از نشانی فعلی دستگاه قرار گرفت.")
    if any(r.errors["non-public"] or r.check in ("same-ip", "control") for r in rows):
        tips.append("بعضی پاسخ‌ها مشکوک بودند. شبکه یا نرم‌افزار واسط ممکن است نشانی‌ها را تغییر دهد.")
    if any(r.errors["permission"] for r in rows):
        tips.append("دسترسی شبکه برای بعضی درخواست‌ها مجاز نبود.")
    heading = "رتبه‌بندی" if best else "نتایج آزمون"
    failed = ""
    if others:
        failed = f"""<details {'' if best else 'open'}><summary>خارج از رتبه‌بندی · {fa(len(others))} نشانی</summary>
                     {table(others)}</details>"""
    return f"""<!doctype html>
<html lang="fa" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>پینگ‌آزما | نتیجهٔ سنجش دی‌ان‌اس</title>
<style>
{report_font()}
*{{box-sizing:border-box}}body{{margin:0 auto;padding:32px 4%;max-width:1220px;background:#f4f7f9;color:#152e43;
font:15px/1.85 Vazir,Tahoma,'Geeza Pro',Arial,sans-serif}}header,article{{display:flex;gap:14px;flex-wrap:wrap}}
header{{align-items:center;justify-content:space-between}}header span,h2,sub,.why,footer{{color:#506478}}
h1{{font-size:clamp(23px,3vw,34px);line-height:1.35}}h2{{font-size:15px;margin:0 0 6px}}
section,.wrap,details{{border:1px solid #dce5eb;border-radius:16px;background:white}}
article{{margin:22px 0}}section{{flex:1 1 270px;padding:20px 24px}}
section:first-child{{background:#11354a;color:#fff;border-color:#11354a}}
section:first-child h2{{color:#c6e7ea}}strong{{font-size:34px;line-height:1.4}}
.name{{margin-top:8px;font-size:15px;font-weight:bold}}code{{display:block;direction:ltr;text-align:right;
font:14px/1.55 ui-monospace,Menlo,Consolas,monospace;user-select:all;overflow-wrap:anywhere}}
section code{{font-size:17px}}.wrap{{overflow:auto}}table{{width:100%;border-collapse:collapse;white-space:nowrap}}
th,td{{padding:13px 15px;text-align:right;border-bottom:1px solid #e8eef2}}
th{{background:#e8eff3;font-size:13px}}.who{{font-weight:bold}}tr:hover{{background:#f3fbfa}}
.med{{min-width:125px;font-weight:bold}}i{{display:block;min-width:2px;height:5px;border-radius:3px;
background:#098678;margin-top:5px}}small{{background:#d9f3ec;color:#115e55;padding:2px 6px;
border-radius:6px;margin-left:6px}}sub{{display:block;font-size:12px}}.why{{font-size:13px;min-width:170px;
max-width:280px;white-space:normal}}details{{margin:18px 0}}summary{{cursor:pointer;padding:14px 18px;font-weight:bold}}
footer{{margin-top:24px;font-size:14px}}footer p{{margin:7px 0}}h3{{margin:27px 0 9px}}p{{margin:10px 0}}
@media(max-width:600px){{body{{padding:14px}}header{{gap:0}}th,td{{padding:12px 9px}}}}
</style>
<header><h1>پینگ‌آزما | سنجش دی‌ان‌اس</h1><span>{ltr(now.strftime('%Y-%m-%d  %H:%M %z'))}</span></header>
<div>از {fa(len(rows))} نشانی، {fa(len(reliable))} نشانی شرایط رتبه‌بندی را داشتند. تنظیمات شبکه تغییری نکرد.</div>
<article>{cards}</article>
{''.join('<p>' + t + '</p>' for t in tips)}
<h3>{heading}</h3>
<p>زمان‌ها بر حسب میلی‌ثانیه هستند. عدد کمتر یعنی پاسخ سریع‌تر.</p>
{table(reliable)}{failed}
<footer><h3>روش آزمون</h3>
<p>برای هر نشانی تا {fa(rows[0].total)} درخواست با مهلت {fa(args.timeout)} ثانیه فرستادیم.
نشانی‌های هر دو نسخهٔ پروتکل اینترنت را با درخواست رکورد {ltr('A')} روی درگاه ۵۳ سنجیدیم.
در صورت ناقص بودن پاسخ {ltr('UDP')}، زمان تلاش مجدد با {ltr('TCP')} هم حساب می‌شود.</p>
<p>برای ورود به رتبه‌بندی، حداقل ۹۰٪ پاسخ‌ها باید معتبر باشند و سرور باید نام ناموجود را تشخیص دهد.
ابتدا تعداد پاسخ‌های معتبر، سپس میانهٔ زمان پاسخ و در صورت تساوی صدک ۹۵ ملاک است.
صدک ۹۵ زمانی است که دست‌کم ۹۵٪ پاسخ‌های معتبر تا آن زمان رسیده‌اند.</p>
<p>{'پینگ در این اجرا غیرفعال است.' if args.no_ping else 'پینگ، میانهٔ زمان رفت‌وبرگشت بسته‌های ' + ltr('ICMP') + ' است. برای انتخاب کمترین پینگ دست‌کم دو پاسخ لازم است. نبود پینگ روی رتبهٔ دی‌ان‌اس اثر ندارد.'}
این آزمون سرعت دانلود یا پینگ بازی را اندازه نمی‌گیرد.</p>
<p>«فعلی» یعنی نشانی در تنظیمات دستگاه دیده شده است. حافظهٔ موقت، مسیر شبکه و تغییر مسیر درخواست‌ها می‌توانند نتیجه را تغییر دهند.
هویت سرور در این روش تأیید نمی‌شود. سرویس‌ها ممکن است سیاست‌های متفاوتی برای فیلتر و حریم خصوصی داشته باشند.</p>
<p>دامنه‌های آزمایش‌شده شامل {ltr(', '.join(DOMAINS))} و یک نام تصادفی با پسوند {ltr('.invalid')} برای کنترل پاسخ بودند.</p></footer>
</html>"""


def entrypoint():
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\nStopped.")
        sys.exit(130)


if __name__ == "__main__":
    entrypoint()
