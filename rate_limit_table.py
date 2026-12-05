"""Rate limit table, primarily used by the request handler"""

from datetime import datetime

class RateLimitTable:
    """Rate limit table, primarily used by the request handler"""
    def __init__(self):
        self._rate_limit_table = {}

    @property
    def table(self):
        """Return the current rate limit table."""
        return self._rate_limit_table

    def reset(self):
        """Reset the rate limit table."""
        self._rate_limit_table = {}

    def rate_limit(self, client_ip):
        """Get the rate limit for a specific client IP."""
        return self._rate_limit_table.get(client_ip, (datetime.now(), 0))

    def increment_rate_limit(self, client_ip):
        """Increment the rate limit for a specific client IP."""
        if client_ip not in self._rate_limit_table:
            self._rate_limit_table[client_ip] = (datetime.now(), 1)
            return

        start_time, rate = self._rate_limit_table[client_ip]
        self._rate_limit_table[client_ip] = (start_time, rate + 1)

    def decrement_rate_limit(self, client_ip):
        """Decrement the rate limit for a specific client IP."""
        if client_ip not in self._rate_limit_table:
            self._rate_limit_table[client_ip] = (datetime.now(), 0)
            return

        start_time, rate = self._rate_limit_table[client_ip]
        self._rate_limit_table[client_ip] = (start_time, rate - 1)

    def reset_rate_limit(self, client_ip):
        """Reset the rate limit for a specific client IP."""
        self._rate_limit_table[client_ip] = (datetime.now(), 0)
