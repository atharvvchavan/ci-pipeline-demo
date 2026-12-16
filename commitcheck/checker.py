"""Commit message rules.

Pure functions with no Flask inside. That keeps them quick to test and easy to explain.
"""

from __future__ import annotations

import os

import re
from dataclasses import asdict, dataclass, field
from typing import Any

DEFAULT_TYPES: tuple[str, ...] = (
    "feat",
    "fix",
    "docs",
    "style",
    "refactor",
    "test",
    "chore",
    "ci",
    "build",
    "perf",
    "revert",
)

HEADER_RE = re.compile(
    r"^(?P<type>[A-Za-z]+)(?:\((?P<scope>[^)]+)\))?(?P<breaking>!)?: (?P<subject>.+)$"
)
HASH_RE = re.compile(r"^[0-9a-f]{7,40}\s+")


@dataclass(frozen=True)
class Config:
    allowed_types: tuple[str, ...] = DEFAULT_TYPES
    max_length: int = 72
    require_scope: bool = False


@dataclass(frozen=True)
class Rule:
    id: str
    label: str
    passed: bool
    hint: str


@dataclass(frozen=True)
class Result:
    rules: list[Rule] = field(default_factory=list)

    @property
    def valid(self) -> bool:
        return all(rule.passed for rule in self.rules)

    @property
    def score(self) -> int:
        if not self.rules:
            return 0
        return round(100 * sum(rule.passed for rule in self.rules) / len(self.rules))

    def to_dict(self) -> dict[str, Any]:
        return {
            "valid": self.valid,
            "score": self.score,
            "rules": [asdict(rule) for rule in self.rules],
        }


def _rule(rule_id: str, label: str, passed: bool, hint: str) -> Rule:
    return Rule(rule_id, label, passed, "" if passed else hint)


def check(message: str, config: Config | None = None) -> Result:
    """Check one commit message and return one pass/fail entry per rule."""
    cfg = config or Config()
    text = message.strip()
    if not text:
        return Result([_rule("format", "Message is not empty", False, "The message is empty.")])

    lines = text.splitlines()
    header = lines[0]
    match = HEADER_RE.match(header)
    parsed = match is not None
    commit_type = match["type"] if match else ""
    scope = match["scope"] if match else None
    subject = match["subject"] if match else ""

    fix_format = "Fix the first line format first."
    return Result(
        [
            _rule(
                "format",
                "First line looks like type(scope): subject",
                parsed,
                "Write it like feat(api): add login endpoint.",
            ),
            _rule(
                "type",
                "Type is on the allowed list",
                parsed and commit_type in cfg.allowed_types,
                f"Use one of: {', '.join(cfg.allowed_types)}." if parsed else fix_format,
            ),
            _rule(
                "scope",
                "A scope is given" if cfg.require_scope else "Scope is optional",
                parsed and (not cfg.require_scope or bool(scope)),
                "Add a scope, like feat(api): add login." if parsed else fix_format,
            ),
            _rule(
                "length",
                f"First line is at most {cfg.max_length} characters",
                len(header) < cfg.max_length,
                f"The first line is {len(header)} characters. The limit is {cfg.max_length}.",
            ),
            _rule(
                "case",
                "Subject starts with a lower-case letter",
                parsed and not subject[0].isupper(),
                "Start the subject with a lower-case letter." if parsed else fix_format,
            ),
            _rule(
                "stop",
                "Subject does not end with a full stop",
                parsed and not subject.endswith("."),
                "Remove the full stop at the end." if parsed else fix_format,
            ),
            _rule(
                "blank",
                "Blank line between first line and body",
                len(lines) < 2 or not lines[1].strip(),
                "Leave an empty line after the first line.",
            ),
        ]
    )


def check_many(text: str, config: Config | None = None) -> dict[str, Any]:
    """Check many messages, one per line. A leading git hash is ignored."""
    cfg = config or Config()
    messages = [HASH_RE.sub("", line.strip()) for line in text.splitlines() if line.strip()]
    results = [check(message, cfg) for message in messages]
    passed = sum(result.valid for result in results)
    return {
        "total": len(results),
        "passed": passed,
        "rate": round(100 * passed / len(results)) if results else 0,
        "items": [
            {"message": message, **result.to_dict()}
            for message, result in zip(messages, results, strict=True)
        ],
    }
