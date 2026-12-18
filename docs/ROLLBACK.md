# Rollback runbook

## When to use it
A release is live and something is wrong: wrong output, errors, or an unhealthy app. **Roll back first, investigate second.**

## Why it is fast and safe
- Every release is an immutable image, identified by its digest.
- The previous release is still on the VM's disk. A rollback restarts it. Nothing is built or downloaded.
- The app is stateless, so there is no data to restore.

## Option 1: the GitHub button (default)
1. **Actions → Rollback → Run workflow**
2. Branch `main`, environment `production`, leave `image` empty
3. Click **Run workflow** and wait for green (about 20 seconds)
4. Verify (below)

## Option 2: from the VM (if GitHub is down)
```bash
ssh -p 2222 atharvv@127.0.0.1
cd ~/ci-pipeline-demo
bash deploy/rollback.sh production
```

## Option 3: automatic
- `deploy.sh` waits up to 20 seconds for `/health`. If it never answers, the previous image is restored.
- If the production smoke test fails after a deploy, the pipeline runs `rollback.sh` by itself.

## Verify
```bash
curl -s http://localhost:8000/health       
bash deploy/status.sh                       
```

## After a rollback
`main` still has the bad commit. Run `git revert <bad-commit>` and push. The pipeline redeploys good code. Never leave main and production out of step.

## Rolling back twice
`rollback.sh` swaps the last two releases, so running it twice returns to where you started.

## Limits
- Only one release back is remembered. Older releases can be redeployed with the Rollback workflow's `image` field, using an image from the history.
- Database changes would need their own plan. This app has no database.

## Drill log
I tested the rollback on 16/12/2026.

| Step | Result |
|---|---|
| Bad release shipped (passed CI) | perfect message scored 88 instead of 100 |
| Rollback by GitHub button | took PASTE_SECONDS seconds, score back to 100 |
| Rollback from the VM script | took PASTE_SECONDS seconds, worked in both directions |
| Automatic rollback (wrong image) | production stayed on the good release |
| Fix forward | `git revert` pushed, new release deployed with good code |

Deploy history from the VM:

| Time | Environment | Action | Image |
|---|---|---|---|
| 2026-12-18T11:05:04+00:00 | staging | deploy | `sha256:ae733ae72344` |
| 2026-12-18T11:05:34+00:00 | production | deploy | `sha256:ae733ae72344` |
| 2026-12-18T11:10:30+00:00 | staging | deploy | `sha256:d180e4eb6969` |
| 2026-12-18T11:10:55+00:00 | production | deploy | `sha256:d180e4eb6969` |
| 2026-12-18T11:12:53+00:00 | production | rollback | `sha256:ae733ae72344` |
| 2026-12-18T11:17:58+00:00 | production | rollback | `sha256:d180e4eb6969` |
| 2026-12-18T11:18:40+00:00 | production | failed | `nginx:alpine` |
| 2026-12-18T11:18:42+00:00 | production | auto-rollback | `sha256:d180e4eb6969` |