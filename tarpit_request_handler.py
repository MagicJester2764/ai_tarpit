"""A module that defines the TarpitRequestHandler class for handling HTTP requests."""

from http.server import BaseHTTPRequestHandler
from secrets import randbits
from datetime import datetime
from rate_limit_table import RateLimitTable
from tarpit_common import DEFAULT_MODEL, DEFAULT_RATE_LIMIT_COUNT, DEFAULT_RATE_LIMIT_SECS, \
                          create_options, shorten_model_name
from tarpit_config import TarpitConfig
from tarpit_stream import TarpitStream

class TarpitRequestHandler(BaseHTTPRequestHandler):
    """A request handler that uses the TarpitStream to generate fake HTML pages for incoming
        HTTP requests."""

    config = TarpitConfig(DEFAULT_MODEL, DEFAULT_RATE_LIMIT_SECS, DEFAULT_RATE_LIMIT_COUNT, False)
    rate_limit_table = RateLimitTable()
    _stream_table = {}

    def do_GET(self):
        """Handle GET requests by generating a fake HTML page based on the requested URL."""
        self._handle_request("GET")

    def do_POST(self):
        """Handle POST requests by generating a fake HTML page based on the requested URL."""
        self._handle_request("POST")

    def _handle_request(self, method):
        client_ip = self.client_address[0]
        client_start_time, client_rate = self.rate_limit_table.rate_limit(client_ip)

        if self.config.debug_mode and method == "GET" and \
           self.path in ("/debug/reset_rate_limit", "/debug/reset_rate_limit/"):
            self.rate_limit_table.reset_rate_limit(client_ip)
            self.wfile.write(b"Rate limit reset successfully")
            return

        if (datetime.now() - client_start_time).seconds > self.config.rate_limit_secs:
            self.rate_limit_table.reset_rate_limit(client_ip)
            client_start_time, client_rate = self.rate_limit_table.rate_limit(client_ip)

        if client_rate >= self.config.rate_limit_count:
            self.send_response(429)
            self.send_header("Content-type", "text/html")
            self.end_headers()
            self.wfile.write(b"<html><body><h1>429 Too Many Requests</h1></body></html>")
            return

        self.rate_limit_table.increment_rate_limit(client_ip)

        if method not in ["GET", "POST"]:
            self.send_response(405)
            self.end_headers()
            return

        if method == "GET" and self.path == "/favicon.ico":
            self.send_response(404)
            self.end_headers()
            return

        self.send_response(200)
        self.send_header("Content-type", "text/html")
        self.end_headers()

        if self.config.debug_mode and method == "GET" and \
           self.path in ("/debug", "/debug/"):
            self.wfile.write(b"<html><body>"
                             b"<h1>Debug Menu</h1>"
                             b"<h2><a href='/debug/reset_rate_limit'>Reset rate limit</a></h2>"
                             b"<h2><a href='/debug/model'>View model</a></h2>"
                             b"</body></html>")
            return

        if self.config.debug_mode and method == "GET" and \
           self.path in ("/debug/model", "/debug/model/"):
            model = self.config.model
            self.wfile.write(f"<html><body><h1>Current Model: {model} "
                             f"({shorten_model_name(model)})</h1></body></html>".encode())
            return

        try:
            options = create_options(seed=randbits(32))

            if client_ip not in self._stream_table:
                self._stream_table[client_ip] = TarpitStream(self.config.model, options, client_ip)

            tarpit_stream = self._stream_table[client_ip]
            tarpit_stream.send_http(method, self.path, self.wfile)
        except ConnectionAbortedError:
            pass  # Client disconnected, ignore the error
