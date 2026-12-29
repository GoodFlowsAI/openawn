"""A small website served on 127.0.0.1 for tests, so no test needs the internet.

    with serve({"/": page("Home"), "/robots.txt": text("User-agent: *")}) as site:
        site.url        # http://127.0.0.1:PORT
        site.requests   # paths requested, in order
        site.most_at_once

Each route is a Response: body, status, content type, extra headers and a delay.
Unknown paths return 404.
"""

import threading
import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


@dataclass
class Response:
    body: bytes = b""
    status: int = 200
    content_type: str = "text/html; charset=utf-8"
    headers: dict[str, str] = field(default_factory=dict)
    delay: float = 0.0  # seconds before answering


def page(title: str, body: str = "", lang: str = "en") -> Response:
    html = (
        f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8">'
        f"<title>{title}</title></head><body><h1>{title}</h1>{body}</body></html>"
    )
    return Response(html.encode())


def text(content: str, content_type: str = "text/plain; charset=utf-8") -> Response:
    return Response(content.encode(), content_type=content_type)


def xml(content: str) -> Response:
    return Response(content.encode(), content_type="application/xml")


def redirect(location: str, status: int = 301) -> Response:
    return Response(status=status, headers={"Location": location})


def sitemap(urls: list[str]) -> Response:
    rows = "".join(f"<url><loc>{url}</loc></url>" for url in urls)
    return xml(f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{rows}</urlset>')


def sitemap_index(urls: list[str]) -> Response:
    rows = "".join(f"<sitemap><loc>{url}</loc></sitemap>" for url in urls)
    return xml(
        f'<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{rows}</sitemapindex>'
    )


class FixtureSite:
    def __init__(self, routes: dict[str, Response]) -> None:
        self.routes = routes
        self.requests: list[str] = []
        self.headers: list[dict[str, str]] = []
        self.in_flight = 0
        self.most_at_once = 0
        self.lock = threading.Lock()
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), self.handler_class())
        self.server.daemon_threads = True
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}"

    def handler_class(self) -> type[BaseHTTPRequestHandler]:
        site = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                site.answer(self)

            def log_message(self, format: str, *args: object) -> None:
                pass  # keep test output quiet

        return Handler

    def answer(self, request: BaseHTTPRequestHandler) -> None:
        with self.lock:
            self.requests.append(request.path)
            self.headers.append(dict(request.headers))
            self.in_flight += 1
            self.most_at_once = max(self.most_at_once, self.in_flight)
        try:
            response = self.routes.get(request.path, Response(b"Not found", status=404))
            time.sleep(response.delay)
            request.send_response(response.status)
            request.send_header("Content-Type", response.content_type)
            request.send_header("Content-Length", str(len(response.body)))
            for name, value in response.headers.items():
                request.send_header(name, value)
            request.end_headers()
            request.wfile.write(response.body)
        except (BrokenPipeError, ConnectionResetError):
            pass  # the client gave up (a timeout test)
        finally:
            with self.lock:
                self.in_flight -= 1


@contextmanager
def serve(routes: dict[str, Response]) -> Iterator[FixtureSite]:
    site = FixtureSite(routes)
    thread = threading.Thread(target=site.server.serve_forever, daemon=True)
    thread.start()
    try:
        yield site
    finally:
        site.server.shutdown()
        site.server.server_close()
