<div align="center">

# 🔍 Commit Check Pro

**A commit-message scorer, shipped by a pipeline that tests it, deploys it, and can undo it.**

[![CI/CD](https://github.com/atharvvchavan/ci-pipeline-demo/actions/workflows/ci.yml/badge.svg)](https://github.com/atharvvchavan/ci-pipeline-demo/actions)
![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/flask-3.1-000000?logo=flask&logoColor=white)
![Docker](https://img.shields.io/badge/docker-ghcr.io-2496ED?logo=docker&logoColor=white)
![Lint](https://img.shields.io/badge/lint-ruff-D7FF64)
![Types](https://img.shields.io/badge/types-mypy%20strict-2A6DB2)
![Coverage](https://img.shields.io/badge/coverage-%E2%89%A590%25-brightgreen)

[The app](#-the-app) · [Pipeline](#-the-pipeline) · [Deploy](#-deploy-one-artefact-promoted) · [Rollback](#-rollback) · [History](#-commit-and-run-history) · [Run it](#-run-it-locally) · [Decisions](#-decisions-i-made)

</div>

---

## ✨ The app

Paste a git commit message and get an instant **score ring** with a per-rule checklist. Paste a whole `git log --oneline` and get a **pass rate** for the batch.

| Feature | Details |
|---|---|
| 🎯 Live scoring | The ring and checklist update as you type |
| 📋 Batch mode | One message per line, leading git hashes are ignored |
| 🔌 JSON API | `POST /api/check`, `POST /api/batch`, `GET /config`, `GET /health` |
| 🏷️ Build stamp | The footer and `/health` show the commit the image was built from |
| ⚙️ Env-var config | Max length, allowed types, scope rule |
| 🌗 Dark mode | Follows the system setting |

---

## 🚦 The pipeline

One workflow, `.github/workflows/ci.yml`, runs on **every push** and **every pull request**.

```mermaid
flowchart LR
  A([Push or pull request]) --> B[Lint<br/>ruff + mypy]
  A --> C[Test<br/>pytest, 3.11 and 3.12]
  A --> D[Security<br/>bandit + pip-audit]
  B --> E[Build image<br/>ONCE]
  C --> E
  D --> E
  E -->|main only| F[Deploy to staging<br/>+ smoke test]
  F -->|same digest| G[Deploy to production<br/>+ smoke test]
  G -->|smoke test fails| H([Automatic rollback])
```

| Job | Install step | What it checks | Fails when |
|---|---|---|---|
| 🧹 **Lint** | `pip install -r requirements-dev.txt` | `ruff check`, `ruff format --check`, `mypy` (strict) | Unused imports, bad formatting, type errors |
| 🧪 **Test** | same | `pytest` on Python 3.11 and 3.12 | A test fails, or coverage is under 90% |
| 🛡️ **Security** | same | `bandit` on our code, `pip-audit` on our packages | Dangerous code or a known-vulnerable library |
| 📦 **Build** | Docker Buildx | Builds the image and records its digest | The Dockerfile is broken |
| 🚀 **Deploy** | self-hosted runner | Staging, smoke test, then production, smoke test | The app is unhealthy or the wrong commit runs |

Branches and pull requests run everything up to **Build**, but **never deploy**.

---

## 🚀 Deploy: one artefact, promoted

The `build` job makes the Docker image **once** and pushes it to GitHub Container Registry. Its **digest** (the image's fingerprint) is passed to both stages. Neither stage has a build step.

| Requirement | How it is met |
|---|---|
| **Deploy triggered from `main`** | Deploy jobs only run on a `push` to `main`. The `production` environment only accepts `main` |
| **One artefact, not rebuilt** | Staging and production both receive `ghcr.io/atharvvchavan/ci-pipeline-demo@sha256:…`. The last step compares the two containers' image IDs and fails if they differ |
| **Tested rollback** | See [Rollback](#-rollback) and [docs/ROLLBACK.md](docs/ROLLBACK.md) |

| Environment | Port | Container |
|---|---|---|
| Staging | 8001 | `commit-check-staging` |
| Production | 8000 | `commit-check-production` |

Each run page ends with summary tables: the image built once, what staging got, what production got, and **Same artefact? yes**.

### How the deploy works on my VM
GitHub's computers cannot reach a VM behind VirtualBox, so a **self-hosted runner** (label `deploy`) lives on the VM and does the delivering. The runner only takes jobs from this repo, and the deploy jobs only run on `main`.

| Script | What it does |
|---|---|
| `deploy/deploy.sh` | Starts an image in an environment, waits for `/health`, and **restores the previous image** if it never becomes healthy |
| `deploy/smoke.sh` | Checks health, the running commit, and one good and one bad message |
| `deploy/rollback.sh` | Redeploys the previous release |
| `deploy/status.sh` | Shows what is running where. `--markdown` prints the history as a table |

---

## ⏪ Rollback

Three ways to undo a release, from slowest to fastest to need:

| Way | When | How |
|---|---|---|
| 🖱️ **GitHub button** | A bad release got through | Actions → **Rollback** → Run workflow → environment `production` |
| ⌨️ **VM script** | GitHub is unavailable | `bash deploy/rollback.sh production` |
| 🤖 **Automatic** | A release is unhealthy | `deploy.sh` restores the old image itself. A failed production smoke test triggers `rollback.sh` |

**Why it is fast:** every release is an immutable image, and the previous one is still on the VM's disk, so a rollback just restarts it. Nothing is rebuilt or downloaded.

**After a rollback**, `main` still contains the bad commit, so I run `git revert` and push. The pipeline then deploys good code. The full runbook and the recorded drill are in **[docs/ROLLBACK.md](docs/ROLLBACK.md)**.

---

## 🕒 Commit and run history

Every commit and pipeline run is public:

| | Link |
|---|---|
| 📜 All commits | [commits on `main`](https://github.com/atharvvchavan/ci-pipeline-demo/commits/main) |
| 📋 All pipeline runs | [Actions tab](https://github.com/atharvvchavan/ci-pipeline-demo/actions) |
| 🔴 Runs on the deliberately broken branch | [`demo/broken-commit`](https://github.com/atharvvchavan/ci-pipeline-demo/actions/workflows/ci.yml?query=branch%3Ademo%2Fbroken-commit) |
| 🔀 Pull requests | [All PRs](https://github.com/atharvvchavan/ci-pipeline-demo/pulls?q=is%3Apr) |

### 🧪 Task 02: the pipeline fails when it should

| Commit | Branch | Message | Result |
|---|---|---|---|
| [`a37f834`](https://github.com/atharvvchavan/ci-pipeline-demo/commit/a37f834) | `main` | ci: add Commit Check app and CI pipeline | ❌ red: import order caught by lint |
| [`0fd2bd8`](https://github.com/atharvvchavan/ci-pipeline-demo/commit/0fd2bd8) | `main` | fix: sort imports so lint passes | ✅ green |
| [`e82b838`](https://github.com/atharvvchavan/ci-pipeline-demo/commit/e82b838) | `demo/broken-commit` | feat: tweak the length rule (deliberately broken) | ❌ red: an unused import and a wrong `<` |
| [`575f00d`](https://github.com/atharvvchavan/ci-pipeline-demo/commit/575f00d) | `demo/broken-commit` | Revert "feat: tweak the length rule (deliberately broken)" | ✅ green |

```mermaid
gitGraph
  commit id: "a37f834 add app + CI" tag: "red"
  commit id: "0fd2bd8 sort imports" tag: "green"
  branch demo/broken-commit
  commit id: "e82b838 broken" type: REVERSE tag: "red"
  commit id: "575f00d revert" tag: "green"
  checkout main
  merge demo/broken-commit tag: "PR merged"
```

### 🚚 Task 03: deploy and rollback

| Stage | What happened | What it taught |
|---|---|---|
| Added the Dockerfile, deploy scripts and extended workflow | Lint, tests and the image build went green | Build once, promote the digest |
| Pushed before the runner was set up | The deploy job waited, then was cancelled | A queued job needs a runner **with the `deploy` label** |
| First push included the runner folder | GitHub rejected the 358 MB push | Add runner folders to `.gitignore` and run the download commands outside the repo |
| Deploy scripts were missing from GitHub | `deploy/deploy.sh: No such file` | The runner uses the code on GitHub, not the VM's disk |
| Deploy and rollback drills | See [docs/ROLLBACK.md](docs/ROLLBACK.md) | CI cannot catch everything, so rollback is the safety net |

---

## ▶️ Run it locally

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt

bash scripts/ci-local.sh        # the same checks the pipeline runs
flask --app commitcheck.web:create_app run --host 0.0.0.0 --port 8000
```

Open http://localhost:8000. Or as a container:

```bash
docker build --build-arg GIT_SHA=local -t commit-check .
docker run -d --rm --name commit-check -p 8000:8000 commit-check
bash deploy/smoke.sh http://localhost:8000
```

### Settings (environment variables)

| Variable | Default | What it does |
|---|---|---|
| `APP_NAME` | `Commit Check` | Title shown on the page |
| `MAX_HEADER_LENGTH` | `72` | Longest first line (whole number, at least 10) |
| `ALLOWED_TYPES` | `feat,fix,docs,...` | Comma-separated list of allowed commit types |
| `REQUIRE_SCOPE` | `false` | `true` makes a scope like `feat(api):` required |
| `GIT_SHA` | `dev` | Set at build time. Shown in the footer and `/health` |

---

## 🗂️ Project layout

```
.
├── commitcheck/            the app (checker.py = rules, web.py = Flask)
├── tests/                  pytest tests
├── deploy/                 deploy.sh, rollback.sh, smoke.sh, status.sh
├── scripts/ci-local.sh     run the pipeline's checks locally
├── docs/ROLLBACK.md        rollback runbook and drill log
├── .github/workflows/
│   ├── ci.yml              lint, test, security, build, deploy
│   └── rollback.yml        the one-click rollback button
├── Dockerfile
├── requirements.txt        runtime packages
└── requirements-dev.txt    plus the checking tools
```

---

## 🧠 Decisions I made

| Decision | Why |
|---|---|
| Rules live in `checker.py`, away from Flask | Tests are fast and simple |
| Three check jobs run side by side | One commit shows every problem at once |
| Coverage gate at 90% | The pipeline fails if tests are deleted |
| Pinned tool versions | The pipeline doesn't change by itself |
| Upgraded Flask 3.0.3 → 3.1.3 | `pip-audit` found a real vulnerability |
| Build once, deploy by **digest** | A release can't change underneath me, and production runs exactly what staging tested |
| Self-hosted runner | The VM is behind NAT and unreachable from GitHub |
| Deploy only from `main`, fork PRs need approval | The runner executes code on my machine |
| Keep the previous image on disk | Rollback takes seconds and needs no registry |
| `git revert` after a rollback | `main` must match production, and the history stays visible |
| `cancel-in-progress` off on `main` | A new push must never kill a deploy halfway |

---

<div align="center">

Built for **Task 02: Build a CI pipeline** (Level 2) and **Task 03: Deploy automatically with a rollback** (Level 3)

</div>