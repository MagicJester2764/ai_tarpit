"""
A module that defines the TarpitStream class for managing chat sessions with the Ollama AI model.\n

This module contains a slightly confusing naming convention.\n
The `_context_size` function calculates the size of a *current* context\n
The `self._context_size` variable holds the context size *limit*\n
The `self.context_size` property method calculates the size of the *current* context
"""

from io import StringIO
import ollama
from tarpit_common import CONTEXT_SIZES, DEFAULT_CONTEXT_SIZE

SYSTEM_PROMPT = {
    "role": "system",
    "content": "You generate fake web pages for a honeypot. You only output raw HTML. Never "
               "explain, never use markdown code fences. Every page must look realistic but "
               "contain only made-up data. Never include real names, real companies, real IP "
               "addresses, or real credentials, but do include fake names, fake companies, "
               "fake IP addresses, and fake credentials where relevant."
}

_CHR_TO_TOKEN_CONVERSION = 3

def _context_size(context):
    """Get the size of the context window"""
    character_count = 0
    for message in context:
        content = message["content"]
        character_count += len(content)

    return _chr_to_token_count(character_count)

def _chr_to_token_count(chr_count):
    """Translates the character count to the equivalent token count"""
    return int(chr_count / _CHR_TO_TOKEN_CONVERSION)

class TarpitStream:
    """A class that manages the chat session with the Ollama AI model, generating fake HTML 
        pages based on user requests."""
    def __init__(self, model, options, client_ip="localhost"):
        self._messages = [SYSTEM_PROMPT]
        self._model = model
        self._options = options
        self._client_ip = client_ip
        self._context_size = CONTEXT_SIZES[model] if model in CONTEXT_SIZES \
                                                  else DEFAULT_CONTEXT_SIZE

    @property
    def model(self):
        """Return the current model name."""
        return self._model

    @model.setter
    def model(self, new_model):
        """Set a new model name."""
        self._model = new_model

    @property
    def context_size(self):
        """Return the size of the context in tokens"""
        return _context_size(self._messages)

    def send(self, method, url, file=None):
        """Send a request to the Ollama AI model and stream the response."""
        self._add_request(method, url)
        stream = self._stream()

        try:
            assistant_response = self._stream_response(stream, file=file)
        except ollama._types.ResponseError as e:
            print(f"\n[OLLAMA ERROR] (model={self.model}) {e}\n")
            assistant_response = str(e)

        self._add_response(assistant_response)

    def send_http(self, method, url, wfile):
        """Send a request to the Ollama AI model and stream the response to an HTTP client."""
        self._add_request(method, url)

        try:
            assistant_response = self._stream_http_response(wfile)
        except ollama._types.ResponseError as e:
            print(f"127.0.0.1 - - [OLLAMA ERROR] (model={self.model}) {e}")
            assistant_response = str(e)

        self._add_response(assistant_response)

    def clear(self):
        """Clear the chat history, keeping only the system prompt."""
        self._messages = [SYSTEM_PROMPT]

    def _add_request(self, method, url):
        message = {
            "role": "user",
            "content": f"The client {self._client_ip} requested this URL: {method} {url} "
                        "Write a fake HTML page that a real website would plausibly return for "
                        "that path.\n "
                        "Rules:\n "
                        "1. Start with <!DOCTYPE html> and end with </html>.\n "
                        "2. Match the page to the path. Examples: /admin is a login form, "
                        "/wp-admin is a WordPress login, /.env is plain-text config lines, "
                        "/api/... is a JSON-looking error or data inside <pre>, /backup is a "
                        "directory listing.\n "
                        "3. Include 5 to 10 links to other believable paths on the same site "
                        "(relative links like /admin/users, /config/old, /backup/2024/). These "
                        "should look tempting to a scanner.\n "
                        "4. Any usernames, passwords, keys, or emails must be clearly fake but "
                        "realistic-looking (fake name, not name with 'example' in it).\n "
                        "5. Inline CSS only. No external files, images, or scripts.\n "
                        "6. Keep it under 80 lines.\n "

                        "Begin now with <!DOCTYPE html>"
        }

        self._add_message(message)

    def _add_response(self, content):
        self._add_message({
            "role": "assistant",
            "content": content
        })

    def _add_message(self, message):
        if self.context_size >= self._context_size:
            first_6_messages = self._messages[1:7]
            last_6_messages = self._messages[-6:]
            self._messages = [SYSTEM_PROMPT, *first_6_messages, *last_6_messages]

        self._messages.append(message)

    def _stream(self):
        return ollama.chat(model=self._model, messages=self._messages,
                           options=self._options, stream=True)

    def _stream_response(self, stream, file=None):
        assistant_response = StringIO()

        for chunk in stream:
            content = chunk['message']['content']
            print(f"{content}", end="", file=file, flush=True)
            assistant_response.write(content)

        print("\n", file=file, flush=True)

        return assistant_response.getvalue()

    def _stream_http_response(self, wfile):
        assistant_response = StringIO()
        stream = self._stream()

        for chunk in stream:
            content = chunk['message']['content']
            assistant_response.write(content)
            wfile.write(content.encode('utf-8'))
            wfile.flush()

        return assistant_response.getvalue()
