# Integrator — Issue #4202 submission package

**Issue:** [Bounty $9k] Prevent disabled endpoint from receiving queued events — delivery state  
**Branch:** `bounty/issue-4202`  
**Review verdict:** APPROVED (no unresolved `required_changes`)  
**Bounty star gate:** `viewerHasStarred=true` (verified via `gh repo view orchestration-agent/AgentOrchestration`)

---

## Git — committed (clean)

**Commit:** `c12bd34` — `fix(webhook): reject disabled endpoints at delivery state execution`  
**Files (6 only):** `src/webhook/*.py` (5), `tests/test_webhook_delivery.py`

A prior commit incorrectly included `.workflow/`, `BOUNTY_TASK.md`, `__pycache__/`, and `uv.lock`; integrator rewrote history to **one clean commit** on `bounty/issue-4202`.

**Do not add on push:** `.workflow/`, `BOUNTY_TASK.md`, `bounty_meta.json`, `__pycache__/`, `uv.lock`

---

## Test proof (integrator run — not synthesized)

```text
> py -3 -m pytest -q tests/test_webhook_delivery.py
...........                                                              [100%]
11 passed in 0.03s
```

**Full suite note:** `py -3 -m pytest -q` fails on this Windows host during collection (`ModuleNotFoundError: resource` in `src/agent/sandbox.py` — Unix-only). Upstream CI (`.github/workflows/ci.yml`) runs on Linux; include the webhook test output above in the PR and rely on CI for the full matrix.

---

## PR draft

### Title

```
fix(webhook): prevent disabled endpoints from receiving queued events (#4202)
```

### Body

```markdown
Fixes #4202

/claim #4202

## Summary

Adds a workspace-scoped webhook **delivery state** module that validates endpoint
state before enqueue and re-validates at `process_next()` / `retry()` so disabled,
revoked, or expired endpoints never receive queued events (TOCTOU-safe).

- `EndpointRegistry` — workspace-scoped endpoints with `assert_deliverable()`
- `DeliveryState` — queue, idempotent enqueue, execution-time re-validation
- Public records and callbacks strip internal-only fields

## Test plan

```bash
py -3 -m pytest -q tests/test_webhook_delivery.py
```

```
...........                                                              [100%]
11 passed in 0.03s
```

Coverage:
- Valid delivery to enabled endpoints
- Rejected enqueue for disabled / revoked / expired
- Disabled after queue → `permanently_failed`, no dispatch
- Retry re-validates state; no extra dispatch after disable
- Idempotent enqueue
- Workspace isolation (cross-workspace lookup fails)
- Public record and callback field hygiene

## Bounty gate

- Repo starred: yes (`gh repo view orchestration-agent/AgentOrchestration --json viewerHasStarred`)
- No secrets or tokens in this PR
```

---

## Pre-push checklist

| Step | Status |
|------|--------|
| Review approved, no blockers | Done |
| Star repo | Done |
| Comment `/attempt` on issue #4202 | **Human** — before or with PR |
| Commit fix files (6 files only) | **Done** (`c12bd34`) |
| Push `bounty/issue-4202` | **Pending** |
| Open PR with `Fixes #4202` and `/claim #4202` | **Pending** |
| Paste real pytest output in PR body | Ready (above) |

---

## Known submission risks (documented, not fixed per integrator scope)

The adversarial review noted competitive gaps (greenfield module, global idempotency keys,
`dispatch_fn` receives raw records). These were **not** treated as workflow blockers
(`required_changes` empty). Maintainer may still prefer deeper integration; address in
follow-up only if requested.
