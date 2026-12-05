"""Tarpit config primarily used by the request handler"""

class TarpitConfig:
    """Tarpit config primarily used by the request handler"""
    def __init__(self, model, rate_limit_secs, rate_limit_count, debug_mode):
        self._model = model
        self._rate_limit_secs = rate_limit_secs
        self._rate_limit_count = rate_limit_count
        self._debug_mode = debug_mode

    @property
    def model(self):
        """Return the current model name."""
        return self._model

    @model.setter
    def model(self, new_model):
        """Set a new model name."""
        self._model = new_model

    @property
    def rate_limit_secs(self):
        """Return the rate limit duration in seconds."""
        return self._rate_limit_secs

    @rate_limit_secs.setter
    def rate_limit_secs(self, new_secs):
        """Set a new rate limit duration in seconds."""
        self._rate_limit_secs = new_secs

    @property
    def rate_limit_count(self):
        """Return the maximum number of requests allowed within the rate limit duration."""
        return self._rate_limit_count

    @rate_limit_count.setter
    def rate_limit_count(self, new_count):
        """Set a new maximum number of requests allowed within the rate limit duration."""
        self._rate_limit_count = new_count

    @property
    def debug_mode(self):
        """Return whether debug mode is on or off"""
        return self._debug_mode

    @debug_mode.setter
    def debug_mode(self, mode):
        """Set debug mode to `mode` (bool)"""
        self._debug_mode = mode
