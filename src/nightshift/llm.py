"""Model client for any OpenAI-compatible chat API with tool calling. Stdlib only."""

import http.client
import json
import os
import socket
import ssl
from urllib.parse import urlsplit

from .control import Killed, KillSwitch

RETRY_STATUS = {408, 409, 429, 500, 502, 503, 504, 529}


class ModelError(Exception):
    pass


class Unavailable(ModelError):
    """This model cannot answer right now; a backup model may."""


class ChatModel:
    def __init__(self, base_url: str, api_key: str, model: str, kill: KillSwitch,
                 timeout: float = 90, retries: int = 3, on_retry=None, fallbacks=(),
                 on_fallback=None):
        url = urlsplit(base_url.rstrip("/") + "/chat/completions")
        local = url.hostname in ("localhost", "127.0.0.1", "::1")
        if url.scheme != "https" and not (url.scheme == "http" and local):
            raise ModelError("the model URL must use https (http is allowed for localhost only)")
        self._url, self._key, self.model = url, api_key, model
        self.kill, self.timeout, self.retries = kill, timeout, retries
        self.on_retry = on_retry or (lambda **_: None)
        self.on_fallback = on_fallback or (lambda **_: None)
        self._spare = [m for m in fallbacks if m and m != model]

    def complete(self, messages: list, tools: list):
        """Return (assistant_message, total_tokens).

        Temporary failures are retried. If a model stays unavailable, the next backup
        model from the configuration is used for the rest of the run.
        """
        while True:
            try:
                return self._complete_one(messages, tools)
            except Unavailable as error:
                if not self._spare:
                    raise
                failed, self.model = self.model, self._spare.pop(0)
                self.on_fallback(failed=failed, now_using=self.model, problem=str(error)[:300])

    def _complete_one(self, messages: list, tools: list):
        body = json.dumps({"model": self.model, "messages": messages, "tools": tools}).encode()
        problem = "no attempt made"
        for attempt in range(1, self.retries + 1):
            self.kill.check()
            delay = 2.0 ** attempt
            try:
                status, headers, raw = self._post(body)
                if status == 200:
                    return self._parse(raw)
                problem = f"HTTP {status}: {raw[:300].decode('utf-8', 'replace')}"
                if status == 404:
                    raise Unavailable(problem)
                if status not in RETRY_STATUS:
                    raise ModelError(problem)
                retry_after = headers.get("retry-after", "")
                if retry_after.isdigit():
                    delay = min(int(retry_after), 60)
            except (OSError, http.client.HTTPException) as error:
                self.kill.check()  # a closed socket may be the kill switch, not the network
                problem = f"network error: {type(error).__name__}: {error}"
            except ValueError as error:
                problem = f"unreadable model reply: {error}"
            if attempt < self.retries:
                self.on_retry(attempt=attempt, wait_seconds=delay, problem=problem)
                self.kill.wait(delay)
        raise Unavailable(f"model failed after {self.retries} attempts. Last: {problem}")

    def _post(self, body: bytes):
        url = self._url
        if url.scheme == "https":
            conn = http.client.HTTPSConnection(url.hostname, url.port, timeout=self.timeout,
                                               context=ssl.create_default_context())
        else:
            conn = http.client.HTTPConnection(url.hostname, url.port, timeout=self.timeout)

        sockets = []

        def abort():
            for sock in sockets:
                try:
                    sock.shutdown(socket.SHUT_RDWR)
                finally:
                    # On Windows shutdown() does not wake a blocked read; closing the
                    # handle does. detach() stops it being closed a second time.
                    if os.name == "nt":
                        handle = sock.detach()
                        if handle >= 0:
                            socket.close(handle)

        unregister = self.kill.register(abort)
        try:
            conn.connect()
            sockets.append(conn.sock)
            self.kill.check()
            conn.request("POST", url.path, body, {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self._key}",
                "User-Agent": "nightshift/0.1",
            })
            response = conn.getresponse()
            data = response.read()
            if self.kill.killed:
                raise Killed("kill switch activated during a model request")
            return response.status, {k.lower(): v for k, v in response.getheaders()}, data
        finally:
            unregister()
            conn.close()

    @staticmethod
    def _parse(raw: bytes):
        payload = json.loads(raw)
        try:
            message = payload["choices"][0]["message"]
            if not isinstance(message, dict):
                raise TypeError("message is not an object")
        except (KeyError, IndexError, TypeError) as error:
            raise ValueError(f"unexpected reply shape: {error}") from error
        usage = payload.get("usage") or {}
        return message, int(usage.get("total_tokens") or 0)
