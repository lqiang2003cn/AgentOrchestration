import pytest

from src.agent.sandbox import (
    AgentSandbox,
    ResourceLimits,
    UnsupportedSandboxLimitError,
)


class TestAgentSandboxLimits:
    def test_resource_limits_disk_mb_is_opt_in(self):
        limits = ResourceLimits()
        assert limits.disk_mb is None

    def test_apply_limits_rejects_disk_mb(self, tmp_path):
        sandbox = AgentSandbox(base_path=str(tmp_path))
        sandbox.create("agent-1")
        limits = ResourceLimits(disk_mb=256)

        with pytest.raises(UnsupportedSandboxLimitError, match="disk_mb"):
            sandbox.apply_limits("agent-1", limits)

    def test_apply_limits_allows_cpu_and_memory_without_disk(self, tmp_path):
        sandbox = AgentSandbox(base_path=str(tmp_path))
        sandbox.create("agent-1")
        limits = ResourceLimits(cpu_time=30, memory_mb=128)

        sandbox.apply_limits("agent-1", limits)
