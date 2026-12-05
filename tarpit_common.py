"""Common constants for the Tarpit application."""

VERSION = "alpha 0.1.0"

QWEN = "qwen2.5:7b-instruct"
LLAMA = "llama3.1:8b"

QWEN_CONTEXT_SIZE = 33_000
LLAMA_CONTEXT_SIZE = 131_000

MODELS = [QWEN, LLAMA]
CONTEXT_SIZES = {
    QWEN: QWEN_CONTEXT_SIZE,
    LLAMA: LLAMA_CONTEXT_SIZE
}

DEFAULT_MODEL = QWEN
DEFAULT_CONTEXT_SIZE = QWEN_CONTEXT_SIZE

DEFAULT_RATE_LIMIT_SECS = 60
DEFAULT_RATE_LIMIT_COUNT = 5
DEFAULT_LOG_FILEPATH = "tarpit_httpd.log"

def create_options(temperature=0.75, seed=1):
    """Create a dictionary of options for the Ollama model."""
    return {
        "temperature": temperature,
        "seed": seed
    }

def shorten_model_name(model_name):
    """Shorten the model name for display purposes."""
    if ":" in model_name:
        return model_name.split(":")[0]
    return model_name
