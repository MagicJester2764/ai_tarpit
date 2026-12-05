"""A module that defines the TarpitStream class for managing 
    chat sessions with the Ollama AI model."""

from io import StringIO
import ollama

SYSTEM_PROMPT = {
    "role": "system",
    "content": "You generate fake web pages for a honeypot. You only output raw HTML. Never "
               "explain, never use markdown code fences. Every page must look realistic but "
               "contain only made-up data. Never include real names, real companies, real IP "
               "addresses, or real credentials."
}

class TarpitStream:
    """A class that manages the chat session with the Ollama AI model, generating fake HTML 
        pages based on user requests."""
    def __init__(self, model, options):
        self._messages = [SYSTEM_PROMPT]
        self._model = model
        self._options = options

    @property
    def model(self):
        """Return the current model name."""
        return self._model

    @model.setter
    def model(self, new_model):
        """Set a new model name."""
        self._model = new_model

    def send(self, method, url, file=None):
        """Send a request to the Ollama AI model and stream the response."""
        self._add_message(method, url)
        stream = self._stream()

        assistant_response = self._stream_response(stream, file=file)

        self._add_response(assistant_response)

    def send_http(self, method, url, wfile):
        """Send a request to the Ollama AI model and stream the response to an HTTP client."""
        self._add_message(method, url)
        assistant_response = self._stream_http_response(wfile)
        self._add_response(assistant_response)

    def clear(self):
        """Clear the chat history, keeping only the system prompt."""
        self._messages = [SYSTEM_PROMPT]

    def _add_message(self, method, url):
        message = {
            "role": "user",
            "content": f"A client requested this URL: {method} {url} "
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

        self._messages.append(message)

    def _add_response(self, content):
        self._messages.append({
            "role": "assistant",
            "content": content
        })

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
