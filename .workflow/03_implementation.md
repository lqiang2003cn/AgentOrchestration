Reviewing the bounty task and repository context to determine the minimal fix.
This is a greenfield webhook delivery subsystem. Exploring the codebase structure and conventions next.
Implementing a minimal webhook delivery subsystem with endpoint validation, workspace scoping, and tests.
Fixing delivery logic, registry validation, and indentation issues.
Implemented a minimal webhook **delivery state** subsystem for bounty issue #4202. The repo had no existing webhook code, so this adds a focused module rather than patching unrelated files.

## What was built

New package `src/webhook/`:

| File | Role |
|------|------|
| `models.py` | `EndpointState`, `DeliveryStatus`, `DeliveryRecord`, public field allowlist |
| `registry.py` | Workspace-scoped endpoint store with `assert_deliverable()` |
| `delivery.py` | `DeliveryState` — validate → queue → deliver/retry with re-validation |
| `errors.py` | `EndpointNotDeliverableError`, `EndpointNotFoundError`, `WorkspaceMismatchError` |

## Fix behavior

1. **Pre-delivery validation** — Endpoint state is checked at enqueue and again at `process_next()` / `retry()` before dispatch.
2. **Disabled endpoint TOCTOU** — If an endpoint is disabled after queueing, delivery is marked `permanently_failed` and is not re-queued.
3. **Workspace isolation** — Endpoints are keyed by `(workspace_id, endpoint_id)`.
4. **Idempotency** — Duplicate `idempotency_key` returns the same record without double-dispatch.
5. **Field hygiene** — Internal fields (`_internal_queue`, `_internal_attempts`) are stripped from public records and callbacks.

## Tests

`tests/test_webhook_delivery.py` — **11 tests**, all passing:

```
py -3 -m pytest -q tests/test_webhook_delivery.py
# 11 passed in 0.03s
```

Coverage includes:
- Valid delivery to enabled endpoints
- Rejected delivery for `disabled` / `revoked` / `expired`
- Retry after disable → permanent failure (no re-queue)
- Idempotent enqueue
- Workspace isolation
- No internal fields in public/callback payloads

## Next steps for bounty submission

1. Star the repo: `gh repo star orchestration-agent/AgentOrchestration`
2. Comment `/attempt` on issue #4202
3. Open a PR referencing `Fixes #4202` and `/claim #4202` with test output

I can commit these changes or open the PR if you want.