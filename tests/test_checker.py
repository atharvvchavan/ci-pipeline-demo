import pytest

from commitcheck.checker import Config, check, check_many


def failed(message: str, config: Config | None = None) -> set[str]:
    return {rule.id for rule in check(message, config).rules if not rule.passed}


@pytest.mark.parametrize(
    "message",
    [
        "feat(api): add login endpoint",
        "fix: handle empty input",
        "feat!: drop the old api",
        "chore(deps): bump flask\n\nA longer body is fine.",
    ],
)
def test_good_messages_pass(message):
    assert check(message).valid


@pytest.mark.parametrize(
    ("message", "rule"),
    [
        ("Fixed stuff.", "format"),
        ("wip: something", "type"),
        ("feat: Add login", "case"),
        ("feat: add login.", "stop"),
        ("feat: add login\nbody with no blank line", "blank"),
    ],
)
def test_bad_messages_fail_the_right_rule(message, rule):
    assert rule in failed(message)


def test_empty_message_fails():
    result = check("   ")
    assert not result.valid
    assert result.score == 0


def test_header_exactly_at_the_limit_is_ok():
    header = "feat: " + "a" * 66
    assert len(header) == 72
    assert check(header).valid


def test_header_one_over_the_limit_fails():
    header = "feat: " + "a" * 67
    assert failed(header) == {"length"}


def test_scope_can_be_required():
    config = Config(require_scope=True)
    assert "scope" in failed("feat: add login", config)
    assert check("feat(api): add login", config).valid


def test_custom_types():
    config = Config(allowed_types=("wip",))
    assert check("wip: try something", config).valid
    assert "type" in failed("feat: add login", config)


def test_score_is_a_percentage():
    result = check("Fixed stuff.")
    assert 0 < result.score < 100


def test_check_many_counts_results():
    summary = check_many("feat: add a\nFixed stuff.\n\nfix: b")
    assert summary["total"] == 3
    assert summary["passed"] == 2
    assert summary["rate"] == 67


def test_check_many_ignores_a_leading_git_hash():
    summary = check_many("a1b2c3d feat(api): add login")
    assert summary["items"][0]["message"] == "feat(api): add login"
    assert summary["passed"] == 1


def test_check_many_with_no_input():
    assert check_many("")["total"] == 0
    assert check_many("")["rate"] == 0
