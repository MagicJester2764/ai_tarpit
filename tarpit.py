"""Ollama AI Shell
This script provides an interactive shell for chatting with an Ollama AI model."""

import contextlib
from http.server import HTTPServer
import multiprocessing
import os
from secrets import randbits
import subprocess
import sys
from tarpit_common import DEFAULT_LOG_FILEPATH, DEFAULT_MODEL, DEFAULT_RATE_LIMIT_COUNT, \
                          DEFAULT_RATE_LIMIT_SECS, VERSION, MODELS, \
                          create_options, shorten_model_name
from tarpit_request_handler import TarpitRequestHandler
from tarpit_stream import TarpitStream

STATUS_SUCCESS = 0
STATUS_FAILURE = 1
STATUS_SWITCH_TO_HTTP = 1001

_SWITCH_STATE = {
    "model": None,
    "rate_limit_secs": None,
    "rate_limit_count": None,
    "debug_mode": None
}

def _clear_screen():
    """Clear the terminal screen."""
    os.system("cls" if os.name == "nt" else "clear")

def _restart_program():
    """Restart the current program in the same terminal."""
    sys.stdout.flush()
    sys.stderr.flush()

    if os.name == "nt":
        # Windows: run a fresh copy as a child and wait, so the shell doesn't take the console back
        result = subprocess.run([sys.executable] + sys.argv, check=False)
        sys.exit(result.returncode)
    else:
        # Linux/macOS: really replace the current process
        os.execv(sys.executable, [sys.executable] + sys.argv)

def run_http_server(host="localhost", port=4200, model=DEFAULT_MODEL,
                    rate_limit_secs=DEFAULT_RATE_LIMIT_SECS,
                    rate_limit_count=DEFAULT_RATE_LIMIT_COUNT,
                    log_filepath=None, debug_mode=False):
    """Run an HTTP server that uses the TarpitRequestHandler to generate fake HTML pages."""
    if log_filepath is not None:
        with open(log_filepath, "a", encoding="utf-8", buffering=1) as log_file, \
            contextlib.redirect_stdout(log_file), contextlib.redirect_stderr(log_file):
            run_http_server(host, port, model, rate_limit_secs, rate_limit_count,
                            debug_mode=debug_mode)
        return

    server_address = (host, port)
    TarpitRequestHandler.rate_limit_table.reset()
    TarpitRequestHandler.config.model = model
    TarpitRequestHandler.config.rate_limit_secs = rate_limit_secs
    TarpitRequestHandler.config.rate_limit_count = rate_limit_count
    TarpitRequestHandler.config.debug_mode = debug_mode
    httpd = HTTPServer(server_address, TarpitRequestHandler)
    print(f"Starting HTTP server on {host}:{port} with model {shorten_model_name(model)}...")
    httpd.serve_forever()

def run_chat_loop():
    """Run the interactive Ollama chat loop."""
    options = create_options(seed=randbits(32))
    tarpit_stream = TarpitStream(DEFAULT_MODEL, options)
    httpd_process = None
    log_filepath = DEFAULT_LOG_FILEPATH

    while True:
        prompt = input(f"AI Tarpit ({shorten_model_name(tarpit_stream.model)}) ~ > ")

        if prompt.strip() == "":
            continue

        if prompt[0] == "/":
            cmd = prompt[1:].strip().lower()

            if cmd in ("exit", "quit"):
                break

            if cmd == "restart":
                if httpd_process is not None and httpd_process.is_alive():
                    httpd_process.terminate()
                    httpd_process.join()
                _restart_program()

            if cmd == "clear":
                tarpit_stream.clear()
                _clear_screen()
                continue

            if cmd == "models":
                print("=== Available Models ===")
                for model in MODELS:
                    print(f"  - {model} ({shorten_model_name(model)})")
                continue

            if cmd == "getmodel":
                print(f"Current model: {tarpit_stream.model}")
                continue

            if cmd == "setmodel":
                new_model = input("Enter new model (e.g., qwen2.5:7b-instruct): ").strip()
                if new_model in MODELS:
                    tarpit_stream.model = new_model
                    print(f"Model changed to: {new_model} ({shorten_model_name(new_model)})")
                elif new_model in [shorten_model_name(m) for m in MODELS]:
                    full_model_name = next(m for m in MODELS if shorten_model_name(m) == new_model)
                    tarpit_stream.model = full_model_name
                    print(f"Model changed to: {full_model_name} "
                          f"({shorten_model_name(full_model_name)})")
                else:
                    print(f"Invalid model. Please choose from: {', '.join(MODELS)}")
                continue

            if cmd == "getratelimitsecs":
                print(f"Current rate limit: {TarpitRequestHandler.config.rate_limit_secs} seconds")
                continue

            if cmd == "setratelimitsecs":
                try:
                    new_rate_limit = int(input("Enter new rate limit in seconds: ").strip())
                    TarpitRequestHandler.config.rate_limit_secs = new_rate_limit
                    print(f"Rate limit changed to: {new_rate_limit} seconds")
                except ValueError:
                    print("Invalid input. Please enter a valid integer for the rate limit.")
                continue

            if cmd == "getratelimitcount":
                print(f"Current rate limit count: {TarpitRequestHandler.config.rate_limit_count}")
                continue

            if cmd == "setratelimitcount":
                try:
                    new_rate_limit_count = int(input("Enter new rate limit count: ").strip())
                    TarpitRequestHandler.config.rate_limit_count = new_rate_limit_count
                    print(f"Rate limit count changed to: {new_rate_limit_count}")
                except ValueError:
                    print("Invalid input. Please enter a valid integer for the rate limit count.")
                continue

            if cmd == "getlogfilepath":
                print(f"Current log file path: {log_filepath}")
                continue

            if cmd == "setlogfilepath":
                new_log_filepath = input("Enter new log file path: ").strip()
                if new_log_filepath:
                    log_filepath = new_log_filepath
                    print(f"Log file path changed to: {log_filepath}")
                else:
                    print("Invalid input. Log file path cannot be empty.")
                continue

            if cmd == "http":
                if httpd_process is not None and httpd_process.is_alive():
                    print("HTTP server is already running (run /httpdstop).")
                    continue
                _SWITCH_STATE["model"] = tarpit_stream.model
                _SWITCH_STATE["rate_limit_secs"] = TarpitRequestHandler.config.rate_limit_secs
                _SWITCH_STATE["rate_limit_count"] = TarpitRequestHandler.config.rate_limit_count
                _SWITCH_STATE["debug_mode"] = TarpitRequestHandler.config.debug_mode
                return STATUS_SWITCH_TO_HTTP

            if cmd == "httpdstart":
                if httpd_process is not None and httpd_process.is_alive():
                    print("HTTP server is already running.")
                    continue
                debug_mode = TarpitRequestHandler.config.debug_mode
                httpd_process = multiprocessing.Process(
                    target=run_http_server,
                    kwargs={
                        "model": tarpit_stream.model,
                        "rate_limit_secs": TarpitRequestHandler.config.rate_limit_secs,
                        "rate_limit_count": TarpitRequestHandler.config.rate_limit_count,
                        "log_filepath": log_filepath,
                        "debug_mode": debug_mode
                    },
                    daemon=True
                )
                httpd_process.start()
                print("HTTP server started.")
                if debug_mode:
                    print("HTTP server: Debug mode enabled")
                continue

            if cmd == "httpdstop":
                if httpd_process is None or not httpd_process.is_alive():
                    print("HTTP server is not running.")
                    continue
                httpd_process.terminate()
                httpd_process.join()
                httpd_process = None
                print("HTTP server stopped.")
                continue

            if cmd == "httpdstatus":
                running = httpd_process is not None and httpd_process.is_alive()
                print(f"HTTP server is {'running' if running else 'stopped'}.")
                if running and TarpitRequestHandler.config.debug_mode:
                    print("HTTP server: Debug mode enabled")
                continue

            if cmd == "version":
                print(f"AI Tarpit version: {VERSION}")
                continue

            if cmd in ("help", "?"):
                print("Available commands:")
                print("\t/exit or /quit - Exit the chat loop")
                print("\t/restart - Restart the program")
                print("\t/clear - Clear the chat history\n")
                print("\t/models - List available models\n")
                print("\t/getmodel - Show the current model")
                print("\t/setmodel - Change the model")
                print("\t/getratelimitsecs - Show the current rate limit duration")
                print("\t/setratelimitsecs - Change the rate limit duration")
                print("\t/getratelimitcount - Show the current rate limit count")
                print("\t/setratelimitcount - Change the rate limit count")
                print("\t/getlogfilepath - Show the current log file path")
                print("\t/setlogfilepath - Change the log file path\n")
                print("\t/http - Switch to HTTP server mode (Switch back with Ctrl+C)")
                print("\t/httpdstart - Start the HTTP server in the background")
                print("\t/httpdstop - Stop the background HTTP server")
                print("\t/httpdstatus - Show the status of the background HTTP server\n")
                print("\t/version - Show the version")
                print("\t/help or /? - Show this help message\n")
                print("\t/getdebug - Show whether debug mode is on or off")
                print("\t/setdebug - Toggle debug mode on or off")
                continue

            if cmd == "getdebug":
                debug_mode = TarpitRequestHandler.config.debug_mode
                print(f"Debug mode is {'on' if debug_mode else 'off'}")
                continue

            if cmd == "setdebug":
                debug_mode = not TarpitRequestHandler.config.debug_mode
                TarpitRequestHandler.config.debug_mode = debug_mode
                print(f"Debug mode is now {'on' if debug_mode else 'off'}")
                continue

            print(f"Unknown command: {prompt}")
            continue

        try:
            method, url = prompt.split(" ", 1)
        except ValueError:
            print("Invalid input. Please enter a method and URL (e.g., GET /admin).")
            continue

        tarpit_stream.send(method, url)

    return STATUS_SUCCESS

def main():
    """Run the interactive Ollama chat loop or HTTP server."""
    cmd = sys.argv[1] if len(sys.argv) > 1 else "chat"

    if cmd == "chat":
        while True:
            if run_chat_loop() == STATUS_SWITCH_TO_HTTP:
                try:
                    run_http_server(model=_SWITCH_STATE["model"],
                                    rate_limit_secs=_SWITCH_STATE["rate_limit_secs"],
                                    rate_limit_count=_SWITCH_STATE["rate_limit_count"],
                                    debug_mode=_SWITCH_STATE["debug_mode"])
                except KeyboardInterrupt:
                    continue
            break
    elif cmd == "http":
        run_http_server()
    else:
        print(f"Unknown command: {cmd}")

if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        pass  # Allow graceful exit on Ctrl+C
