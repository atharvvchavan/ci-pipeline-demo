<div align="center">

# 🔍 Commit Check Pro

**A commit-message scorer with a CI pipeline that fails when it should.**

[![CI](https://github.com/atharvvchavan/ci-pipeline-demo/actions/workflows/ci.yml/badge.svg)](https://github.com/atharvvchavan/ci-pipeline-demo/actions)
![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/flask-3.1-000000?logo=flask&logoColor=white)
![Lint](https://img.shields.io/badge/lint-ruff-D7FF64)
![Types](https://img.shields.io/badge/types-mypy%20strict-2A6DB2)
![Coverage](https://img.shields.io/badge/coverage-%E2%89%A590%25-brightgreen)

[Pipeline](#-the-pipeline) · [Commit history](#-commit-history) · [Red then green](#-red-then-green-the-proof) · [Run it](#-run-it) · [Settings](#-settings) · [Decisions](#-decisions-i-made)

</div>

---

## ✨ What it does

Paste a git commit message and get an instant **score ring** with a per-rule checklist. Paste a whole `git log --oneline` and get a **pass rate** for the batch. It also has a JSON API.

| Feature | Details |
|---|---|
| 🎯 Live scoring | The ring and checklist update as you type |
| 📋 Batch mode | One message per line, git hashes are ignored |
| 🔌 JSON API | `POST /api/check`, `POST /api/batch`, `GET /config`, `GET /health` |
| ⚙️ Env-var config | Max length, allowed types, scope rule |
| 🌗 Dark mode | Follows the system setting |

---

## 🚦 The pipeline

```mermaid
flowchart LR
  A([Push or pull request]) --> B[Lint<br/>ruff + mypy]
  A --> C[Test<br/>pytest on 3.11 and 3.12]
  A --> D[Security<br/>bandit + pip-audit]
  B --> E{All green?}
  C --> E
  D --> E
  E -->|yes| F([✅ Safe to merge])
  E -->|no| G([❌ Fix it first])
```

| Job | Install step | What it checks | Fails when |
|---|---|---|---|
| 🧹 **Lint** | `pip install -r requirements-dev.txt` | `ruff check`, `ruff format --check`, `mypy` (strict) | Unused imports, bad formatting, type errors |
| 🧪 **Test** | same | `pytest` on Python 3.11 and 3.12 | A test fails, or coverage is under 90% |
| 🛡️ **Security** | same | `bandit` on our code, `pip-audit` on our packages | Dangerous code or a known-vulnerable library |

It runs on **every push** and **every pull request**. A newer push cancels the older run on the same branch.

---

## 🌳 Commit history

```mermaid
gitGraph
  commit id: "a37f834 add app + CI" tag: "CI #1 red"
  commit id: "0fd2bd8 sort imports" tag: "CI #2 green"
  branch demo/broken-commit
  commit id: "e82b838 broken" type: REVERSE tag: "CI #3 red"
  commit id: "575f00d revert" tag: "CI #4 green"
  checkout main
  merge demo/broken-commit tag: "PR merged"
```

### 📜 Every commit

| # | Commit | Branch | Message | CI run | Result |
|---|---|---|---|---|---|
| 1 | [`a37f834`](https://github.com/atharvvchavan/ci-pipeline-demo/commit/a37f834) | `main` | ci: add Commit Check app and CI pipeline | #1 | ❌ red |
| 2 | [`0fd2bd8`](https://github.com/atharvvchavan/ci-pipeline-demo/commit/0fd2bd8) | `main` | fix: sort imports so lint passes | #2 | ✅ green |
| 3 | [`e82b838`](https://github.com/atharvvchavan/ci-pipeline-demo/commit/e82b838) | `demo/broken-commit` | feat: tweak the length rule (deliberately broken) | #3 | ❌ red |
| 4 | [`575f00d`](https://github.com/atharvvchavan/ci-pipeline-demo/commit/575f00d) | `demo/broken-commit` | Revert "feat: tweak the length rule (deliberately broken)" | #4 | ✅ green |

Click any commit hash. GitHub shows its tick or cross next to the message, with a link to the full run.

### 🧭 What each commit taught

| Commit | What happened |
|---|---|
| **a37f834** add app + CI | The very first push failed on import order. The pipeline caught it straight away |
| **0fd2bd8** sort imports | `ruff --fix` sorted the imports and the pipeline went green |
| **e82b838** broken | An unused import and a wrong `<` instead of `<=` were pushed on purpose, and the pipeline went red |
| **575f00d** revert | `git revert` undid the damage and kept the red history visible |

---

## 🔴🟢 Red then green: the proof

The Actions history reads like a story:

```
CI #1  ❌  main                 ci: add Commit Check app and CI pipeline
CI #2  ✅  main                 fix: sort imports so lint passes
CI #3  ❌  demo/broken-commit   feat: tweak the length rule (deliberately broken)
CI #4  ✅  demo/broken-commit   Revert "feat: tweak the length rule (deliberately broken)"
```

| | Link |
|---|---|
| 📋 All pipeline runs | [Actions tab](https://github.com/atharvvchavan/ci-pipeline-demo/actions) |
| 🔴 Runs on the broken branch | [demo/broken-commit](https://github.com/atharvvchavan/ci-pipeline-demo/actions/workflows/ci.yml?query=branch%3Ademo%2Fbroken-commit) |
| 🔀 Pull requests | [All PRs](https://github.com/atharvvchavan/ci-pipeline-demo/pulls?q=is%3Apr) |

**What the broken commit contained, and what should catch it:**

| Mistake | Caught by | Error |
|---|---|---|
| `import os` that nothing uses | ruff (Lint job) | `F401 'os' imported but unused` |
| `<=` changed to `<` in the length rule | pytest (Test jobs) | `test_header_exactly_at_the_limit_is_ok` fails |

---

## ▶️ Run it

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt

bash scripts/ci-local.sh        # the same checks the pipeline runs
flask --app commitcheck.web:create_app run --host 0.0.0.0 --port 8000
```

Open http://localhost:8000.

---

## ⚙️ Settings

| Variable | Default | What it does |
|---|---|---|
| `APP_NAME` | `Commit Check` | Title shown on the page |
| `MAX_HEADER_LENGTH` | `72` | Longest first line (whole number, at least 10) |
| `ALLOWED_TYPES` | `feat,fix,docs,...` | Comma-separated list of allowed commit types |
| `REQUIRE_SCOPE` | `false` | `true` makes a scope like `feat(api):` required |

---

## 🧠 Decisions I made

| Decision | Why |
|---|---|
| Rules live in `checker.py`, away from Flask | Tests are fast and simple |
| Three jobs run side by side | One commit can show every problem at once |
| Coverage gate at 90% | The pipeline fails if someone deletes tests |
| Pinned tool versions | The pipeline doesn't change by itself |
| `scripts/ci-local.sh` | Run the same checks before pushing |
| Upgraded Flask 3.0.3 → 3.1.3 | `pip-audit` found a real vulnerability |
| Used `git revert`, not `reset` | The red run stays in the history as evidence |

---

<div align="center">

Built for **Task 02: Build a CI pipeline** · Level 2 of 4

</div>

## 🚀 Deployment and rollback

```mermaid
flowchart LR
  A([Push to main]) --> B[Lint + Test + Security]
  B --> C[Build image ONCE]
  C -->|same digest| D[Staging + smoke test]
  D -->|same digest| E[Production + smoke test]
  E -->|smoke fails| F([Automatic rollback])
```

| Requirement | How it is met |
|---|---|
| Deploy from `main` | Deploy jobs only run on a push to `main`. The `production` environment only accepts `main` |
| One artefact, promoted | One `build` job pushes the image. Staging and production get its **digest**. The pipeline compares image IDs to prove nothing was rebuilt |
| Tested rollback | See [docs/ROLLBACK.md](docs/ROLLBACK.md): a button, a VM script and an automatic rollback, all drilled |

**Decisions:** self-hosted runner because the VM is behind NAT, deploy by digest not by tag so a release can't change underneath me, previous image kept on disk so rollback is instant, `git revert` after a rollback so main matches production.