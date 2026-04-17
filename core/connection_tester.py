from dataclasses import dataclass
from typing import Callable, Optional

import httpx

from core.llm_config import LLMConfig

_ANTHROPIC_BASE = "https://api.anthropic.com"
_ANTHROPIC_MESSAGES = "https://api.anthropic.com/v1/messages"
_ANTHROPIC_VERSION = "2023-06-01"

CHECK_NAMES = [
    "Clé présente",
    "Endpoint accessible",
    "Authentification",
    "Format de réponse",
    "Aller-retour complet",
]


@dataclass
class CheckResult:
    name: str
    status: str   # "idle" | "running" | "pass" | "fail"
    message: str

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, CheckResult):
            return NotImplemented
        return self.name == other.name and self.status == other.status and self.message == other.message


class ConnectionTester:
    def run(
        self,
        config: LLMConfig,
        api_key: Optional[str],
        callback: Callable[[int, "CheckResult"], None],
    ) -> None:
        # Check 1 — key present
        if not api_key:
            callback(0, CheckResult(CHECK_NAMES[0], "fail", "Aucune clé API enregistrée"))
            return
        callback(0, CheckResult(CHECK_NAMES[0], "pass", ""))

        if config.provider == "anthropic":
            health_url = _ANTHROPIC_BASE
            completion_url = _ANTHROPIC_MESSAGES
        else:
            base = config.base_url.rstrip("/")
            health_url = base
            completion_url = f"{base}/chat/completions"

        with httpx.Client(timeout=5.0) as client:
            # Check 2 — endpoint reachable
            try:
                client.get(health_url)
                callback(1, CheckResult(CHECK_NAMES[1], "pass", ""))
            except httpx.TimeoutException:
                callback(1, CheckResult(CHECK_NAMES[1], "fail", "Délai dépassé (5s)"))
                return
            except Exception as exc:
                callback(1, CheckResult(CHECK_NAMES[1], "fail", str(exc)))
                return

            # Check 3 — auth (also retrieves response for checks 4-5)
            try:
                if config.provider == "anthropic":
                    headers = {
                        "x-api-key": api_key,
                        "anthropic-version": _ANTHROPIC_VERSION,
                        "content-type": "application/json",
                    }
                else:
                    headers = {
                        "Authorization": f"Bearer {api_key}",
                        "content-type": "application/json",
                    }
                payload = {
                    "model": config.model,
                    "max_tokens": 10,
                    "messages": [{"role": "user", "content": "Say OK"}],
                }
                response = client.post(completion_url, json=payload, headers=headers)
                if response.status_code in (401, 403):
                    callback(2, CheckResult(CHECK_NAMES[2], "fail",
                                            "Clé invalide ou non autorisée"))
                    return
                callback(2, CheckResult(CHECK_NAMES[2], "pass", ""))
            except Exception as exc:
                callback(2, CheckResult(CHECK_NAMES[2], "fail", str(exc)))
                return

            # Check 4 — response format
            try:
                data = response.json()
                if config.provider == "anthropic":
                    if "content" not in data:
                        callback(3, CheckResult(CHECK_NAMES[3], "fail",
                                                "Format de réponse inattendu (champ 'content' manquant)"))
                        return
                else:
                    if "choices" not in data:
                        callback(3, CheckResult(CHECK_NAMES[3], "fail",
                                                "Format de réponse inattendu (champ 'choices' manquant)"))
                        return
                callback(3, CheckResult(CHECK_NAMES[3], "pass", ""))
            except Exception as exc:
                callback(3, CheckResult(CHECK_NAMES[3], "fail",
                                        f"Format de réponse inattendu: {exc}"))
                return

            # Check 5 — non-empty text
            try:
                if config.provider == "anthropic":
                    text = data["content"][0].get("text", "")
                else:
                    text = data["choices"][0]["message"].get("content", "")
                if not text.strip():
                    callback(4, CheckResult(CHECK_NAMES[4], "fail", "Réponse vide reçue"))
                    return
                callback(4, CheckResult(CHECK_NAMES[4], "pass", ""))
            except Exception as exc:
                callback(4, CheckResult(CHECK_NAMES[4], "fail", str(exc)))
