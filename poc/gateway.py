"""LLM Gateway: the only place that knows which model is used. The LLM Server is Gemini in this demo."""
import functools
import json
import os
import pathlib

LIMITS = {"condense": 2000, "answer": 2000, "summary": 2000, "judge": 2000}  # output tokens per task, including hidden thinking
MAX_INPUT_CHARS = 16000  # roughly 4,000 tokens
MAX_TOKENS_PER_RUN = 300_000  # spending limit
BACKUP_MODELS = ["gemini-3.1-flash-lite", "gemini-3.5-flash-lite"]


class LLMDown(Exception):
    """The model can't answer, so the caller must use the Fallback Assistant."""


def load_env():
    path = pathlib.Path(__file__).with_name(".env")
    if path.exists():
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            key, sep, value = line.partition("=")
            if sep and value.strip() and not key.strip().startswith("#"):
                os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


@functools.lru_cache
def gemini():
    from openai import OpenAI
    return OpenAI(api_key=os.environ["GEMINI_API_KEY"], timeout=10, max_retries=0,
                  base_url="https://generativelanguage.googleapis.com/v1beta/openai/")


class Gateway:
    def __init__(self):
        load_env()
        self.forced_down = False  # the "switch off the model" button in the demo
        self.last_error = ""
        self.tokens = 0
        self.model = os.getenv("GEMINI_MODEL", "gemini-flash-lite-latest")
        self.judge_model = os.getenv("JUDGE_MODEL", "gemini-3-flash-preview")
        self._client = None

    def _call(self, model, task, system, user):
        return self._client.chat.completions.create(
            model=model, max_tokens=LIMITS[task], reasoning_effort="low", response_format={"type": "json_object"},
            messages=[{"role": "system", "content": system}, {"role": "user", "content": user}])

    def ask(self, task, system, user):
        """Run one task and return the parsed JSON answer."""
        if self.forced_down:
            self.last_error = "switched off for the demo"
            raise LLMDown(self.last_error)
        if len(system) + len(user) > MAX_INPUT_CHARS or self.tokens > MAX_TOKENS_PER_RUN:
            self.last_error = "over the token limit"
            raise LLMDown(self.last_error)
        try:
            self._client = self._client or gemini()
            models = [self.model, *BACKUP_MODELS, self.judge_model]
        except KeyError:
            self.last_error = "GEMINI_API_KEY is missing"
            raise LLMDown(self.last_error)
        for model in reversed(models) if task == "judge" else models:
            try:
                reply = self._call(model, task, system, user)
                self.tokens += reply.usage.total_tokens if reply.usage else 0
                result = json.loads(reply.choices[0].message.content)
                if isinstance(result, dict):
                    return result
                self.last_error = f"{model}: not a JSON object"
            except Exception as error:  # busy, over the free limit or cut off: try the next model
                self.last_error = f"{model}: {type(error).__name__}: {str(error)[:200]}"
        raise LLMDown(self.last_error)
