"""A module that defines the TarpitRequestHandler class for handling HTTP requests."""

from http.server import BaseHTTPRequestHandler
from secrets import randbits
from datetime import datetime
from tarpit_common import DEFAULT_MODEL, DEFAULT_RATE_LIMIT_COUNT, DEFAULT_RATE_LIMIT_SECS, \
                          create_options, shorten_model_name
from tarpit_stream import TarpitStream

class TarpitRequestHandler(BaseHTTPRequestHandler):
    """A request handler that uses the TarpitStream to generate fake HTML pages for incoming
        HTTP requests."""

    _model = DEFAULT_MODEL
    _rate_limit_table = {}
    _rate_limit_secs = DEFAULT_RATE_LIMIT_SECS
    _rate_limit_count = DEFAULT_RATE_LIMIT_COUNT
    _debug_mode = False

    def do_GET(self):
        """Handle GET requests by generating a fake HTML page based on the requested URL."""
        self._handle_request("GET")

    def do_POST(self):
        """Handle POST requests by generating a fake HTML page based on the requested URL."""
        self._handle_request("POST")

    @classmethod
    def model(cls):
        """Return the current model name."""
        return cls._model

    @classmethod
    def set_model(cls, new_model):
        """Set a new model name."""
        cls._model = new_model

    @classmethod
    def rate_limit_table(cls):
        """Return the current rate limit table."""
        return cls._rate_limit_table

    @classmethod
    def reset_rate_limit_table(cls):
        """Reset the rate limit table."""
        cls._rate_limit_table = {}

    @classmethod
    def rate_limit(cls, client_ip):
        """Get the rate limit for a specific client IP."""
        return cls._rate_limit_table.get(client_ip, (datetime.now(), 0))

    @classmethod
    def increment_rate_limit(cls, client_ip):
        """Increment the rate limit for a specific client IP."""
        if client_ip not in cls._rate_limit_table:
            cls._rate_limit_table[client_ip] = (datetime.now(), 1)
            return

        start_time, rate = cls._rate_limit_table[client_ip]
        cls._rate_limit_table[client_ip] = (start_time, rate + 1)

    @classmethod
    def decrement_rate_limit(cls, client_ip):
        """Decrement the rate limit for a specific client IP."""
        if client_ip not in cls._rate_limit_table:
            cls._rate_limit_table[client_ip] = (datetime.now(), 0)
            return

        start_time, rate = cls._rate_limit_table[client_ip]
        cls._rate_limit_table[client_ip] = (start_time, rate - 1)

    @classmethod
    def reset_rate_limit(cls, client_ip):
        """Reset the rate limit for a specific client IP."""
        cls._rate_limit_table[client_ip] = (datetime.now(), 0)

    @classmethod
    def rate_limit_secs(cls):
        """Return the rate limit duration in seconds."""
        return cls._rate_limit_secs

    @classmethod
    def set_rate_limit_secs(cls, new_secs):
        """Set a new rate limit duration in seconds."""
        cls._rate_limit_secs = new_secs

    @classmethod
    def rate_limit_count(cls):
        """Return the maximum number of requests allowed within the rate limit duration."""
        return cls._rate_limit_count

    @classmethod
    def set_rate_limit_count(cls, new_count):
        """Set a new maximum number of requests allowed within the rate limit duration."""
        cls._rate_limit_count = new_count

    @classmethod
    def debug_mode(cls):
        """Return whether debug mode is on or off"""
        return cls._debug_mode

    @classmethod
    def set_debug_mode(cls, mode):
        """Set debug mode to `mode` (bool)"""
        cls._debug_mode = mode

    def _handle_request(self, method):
        client_ip = self.client_address[0]
        client_start_time, client_rate = self.rate_limit(client_ip)

        if self.debug_mode() and method == "GET" and \
           self.path in ("/debug/reset_rate_limit", "/debug/reset_rate_limit/"):
            self.reset_rate_limit(client_ip)
            self.wfile.write(b"Rate limit reset successfully")
            return

        if (datetime.now() - client_start_time).seconds > self.rate_limit_secs():
            self.reset_rate_limit(client_ip)
            client_start_time, client_rate = self.rate_limit(client_ip)

        if client_rate >= self.rate_limit_count():
            self.send_response(429)
            self.send_header("Content-type", "text/html")
            self.end_headers()
            self.wfile.write(b"<html><body><h1>429 Too Many Requests</h1></body></html>")
            return

        self.increment_rate_limit(client_ip)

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

        if self.debug_mode() and method == "GET" and \
           self.path in ("/debug", "/debug/"):
            self.wfile.write(b"<html><body>"
                             b"<h1>Debug Menu</h1>"
                             b"<h2><a href='/debug/reset_rate_limit'>Reset rate limit</a></h2>"
                             b"<h2><a href='/debug/model'>View model</a></h2>"
                             b"</body></html>")
            return

        if self.debug_mode() and method == "GET" and \
           self.path in ("/debug/model", "/debug/model/"):
            self.wfile.write(f"<html><body><h1>Current Model: {self._model} "
                             f"({shorten_model_name(self._model)})</h1></body></html>".encode())
            return

        try:
            options = create_options(seed=randbits(32))
            tarpit_stream = TarpitStream(self._model, options)
            tarpit_stream.send_http(method, self.path, self.wfile)
        except ConnectionAbortedError:
            pass  # Client disconnected, ignore the error
