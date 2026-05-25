# Bounty #4021 — Enforce disk_mb or remove the option

**Repo:** orchestration-agent/AgentOrchestration  
**URL:** https://github.com/orchestration-agent/AgentOrchestration/issues/4021  
**Bounty:** $5,000 (Algora)

## Bug
- `ResourceLimits.disk_mb` defaults to 100 but `AgentSandbox.apply_limits` ignores it
- Operators think disk is bounded when it is not

## Fix applied (local branch `bounty/issue-4021`)
- `disk_mb` is opt-in (`None` by default)
- `apply_limits` raises `UnsupportedSandboxLimitError` when `disk_mb` is set
- Regression tests in `tests/test_agent_sandbox_limits.py`

## Submit (you)
```powershell
cd D:\lqtech\to_local\earn-from-bugs\workspaces\orchestration-agent-AgentOrchestration-issue-4058
gh auth login
gh repo star orchestration-agent/AgentOrchestration

# Comment on issue: /attempt #4021

git add src/agent/sandbox.py src/agent/__init__.py tests/test_agent_sandbox_limits.py
git commit -m "fix(sandbox): reject unsupported disk_mb limits (fixes #4021)"
git fork --remote   # or push to your fork
git push -u origin bounty/issue-4021
gh pr create --title "fix(sandbox): reject unsupported disk_mb limits" --body "/claim #4021`n`nFixes #4021`n`n- disk_mb opt-in; fail fast when requested`n- pytest tests/test_agent_sandbox_limits.py -q"
```
