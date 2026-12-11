"""Stable course delivery assignment and the two Infrai reads it uses."""

from __future__ import annotations

import argparse
import hashlib
import os
import time
from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Any, Callable

import requests


BASE_URL = "https://api.infrai.cc"


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    def __init__(self, api_key: str | None = None, request: Callable[..., Any] | None = None):
        self.api_key = api_key or os.environ["INFRAI_API_KEY"]
        self.request = request or requests.request

    def _get(self, path: str, params: dict[str, str] | None = None) -> dict[str, Any]:
        for attempt in range(4):
            response = self.request(
                method="GET",
                url=f"{BASE_URL}{path}",
                params=params,
                headers={"Authorization": f"Bearer {self.api_key}"},
                timeout=20,
            )
            envelope = response.json()
            if response.status_code == 429:
                retry_after = response.headers.get("Retry-After")
                delay = float(retry_after) if retry_after else 2**attempt
                time.sleep(delay)
                continue
            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, response.status_code)
            if response.status_code >= 500:
                response.raise_for_status()
            return envelope.get("data") or {}
        raise RuntimeError("request retry limit reached")

    def resolve_experiment(self, user_id: str, flag_key: str) -> dict[str, Any]:
        # Copyable call shape: client.resolve_experiment(user_id, flag_key)
        user = self._get(f"/v1/auth/user/get/{user_id}")
        flag = self._get(f"/v1/flags/get_value/{flag_key}", params={"user_id": user_id})
        return {"user": user, "flag": flag}


@dataclass(frozen=True)
class CourseRequest:
    user_id: str
    course_id: str
    deadline_at: str
    flag_key: str


@dataclass(frozen=True)
class ExperimentResult:
    user_id: str
    course_id: str
    variant: str
    delivery_mode: str
    deadline_at: str
    educator_report: str


def assign_variant(user_id: str, flag_key: str) -> str:
    digest = hashlib.sha256(f"{flag_key}:{user_id}".encode("utf-8")).digest()
    return "A" if digest[0] < 128 else "B"


def build_course_result(request: CourseRequest, flag_value: Any = None) -> ExperimentResult:
    datetime.fromisoformat(request.deadline_at.replace("Z", "+00:00"))
    variant = flag_value if isinstance(flag_value, str) and flag_value in {"A", "B"} else assign_variant(request.user_id, request.flag_key)
    mode = "guided" if variant == "A" else "self_paced"
    report = f"{request.course_id}: {request.user_id} -> {variant} ({mode}), due {request.deadline_at}"
    return ExperimentResult(request.user_id, request.course_id, variant, mode, request.deadline_at, report)


def main() -> None:
    parser = argparse.ArgumentParser(description="Assign one learner to a stable course delivery variant")
    parser.add_argument("--user-id", required=True)
    parser.add_argument("--flag-key", required=True)
    parser.add_argument("--deadline", required=True)
    parser.add_argument("--course-id", default="intro-to-python")
    args = parser.parse_args()
    request = CourseRequest(args.user_id, args.course_id, args.deadline, args.flag_key)
    print(asdict(build_course_result(request)))


if __name__ == "__main__":
    main()
