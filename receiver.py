import html
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Condition
import secrets, time, sys, webbrowser

def option(name, default):
    """Return the value after `name` in the command line, or `default`."""
    args = sys.argv[1:]
    if name in args:
        i = args.index(name) + 1
        if i < len(args):
            return args[i]
        sys.exit(f"{name} needs a value")
    return default


try:
    port = int(option("--port", "8876"))
    if not 1 <= port <= 65535:
        raise ValueError
except ValueError:
    sys.exit("--port must be a number from 1 to 65535")
site = "https://web.ezykam.com"
base = "http://127.0.0.1:" + str(port)
key = secrets.token_hex(24)
prefix = "/" + key
cv = Condition()
frame = None
stamp = 0
root = Path(__file__).resolve().parent
js = (
    (root / "bridge.js")
    .read_text(encoding="utf-8")
    .replace("URLHERE", base + prefix + "/push")
)


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = 20
    disable_nagle_algorithm = True

    def log_message(self, *args):
        pass

    def reply(self, status, kind="text/plain", data=b""):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header(
            "Connection", "close" if self.close_connection else "keep-alive"
        )
        self.send_header("Cache-Control", "no-store")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src blob:; connect-src 'self'; frame-ancestors 'none'",
        )
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        if self.headers.get("Origin") == site:
            self.send_header("Access-Control-Allow-Origin", site)
            self.send_header("Access-Control-Allow-Methods", "POST")
            self.send_header("Access-Control-Max-Age", "600")
            self.send_header("Access-Control-Allow-Headers", "content-type")
            self.send_header("Access-Control-Allow-Private-Network", "true")
        if data is not None and status != 204:
            self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        if data:
            self.wfile.write(data)

    def allowed(self):
        return (
            self.headers.get("Host") == base[7:]
            and self.path == prefix + "/push"
            and (self.headers.get("Origin") == site)
        )

    def do_OPTIONS(self):
        self.reply(204 if self.allowed() else 403)

    def do_POST(self):
        global frame, stamp
        if not self.allowed():
            self.close_connection = True
            return self.reply(403)
        try:
            n = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            n = 0
        if not 4 <= n <= 4000000:
            self.close_connection = True
            return self.reply(400)
        self.connection.settimeout(20)
        data = self.rfile.read(n)
        if not data.startswith(b"\xff\xd8") or not data.endswith(b"\xff\xd9"):
            return self.reply(400)
        with cv:
            frame = data
            stamp = time.monotonic()
            cv.notify_all()
        self.reply(204)

    def do_GET(self):
        if self.headers.get("Host") != base[7:]:
            return self.reply(403)
        if self.path == prefix + "/":
            return self.reply(200, "text/html; charset=utf-8", page.encode())
        if self.path == prefix + "/frame.jpg":
            if not frame or time.monotonic() - stamp > 3:
                return self.reply(503)
            return self.reply(200, "image/jpeg", frame)
        if self.path != prefix + "/live.mjpg":
            return self.reply(404)
        self.close_connection = True
        self.reply(200, "multipart/x-mixed-replace; boundary=pic", None)
        last = 0
        try:
            while True:
                with cv:
                    if not cv.wait_for(
                        lambda: stamp > last and time.monotonic() - stamp < 3, 10
                    ):
                        return
                    last, data = (stamp, frame)
                self.wfile.write(
                    b"--pic\r\nContent-Type: image/jpeg\r\nContent-Length: "
                    + str(len(data)).encode()
                    + b"\r\n\r\n"
                    + data
                    + b"\r\n"
                )
        except OSError:
            pass


page = (
    (root / "viewer.html")
    .read_text(encoding="utf-8")
    .replace("CODEHERE", html.escape(js))
)
if __name__ == "__main__":
    try:
        server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    except OSError as error:
        sys.exit(
            f"Cannot listen on port {port}: {error.strerror}. "
            f"Is the receiver already running? Stop it, or use --port {port + 1 if port < 65535 else 8877}."
        )
    print(base + prefix + "/", flush=True)
    if "--no-browser" not in sys.argv:
        webbrowser.open(base + prefix + "/")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
