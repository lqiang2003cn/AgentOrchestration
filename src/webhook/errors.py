"""Webhook delivery errors."""

from src.common.errors import AgentOrchestratorError


class EndpointNotFoundError(AgentOrchestratorError):
    def __init__(self, workspace_id: str, endpoint_id: str):
        super().__init__(
            f"Endpoint not found: workspace={workspace_id}, endpoint={endpoint_id}"
        )
        self.workspace_id = workspace_id
        self.endpoint_id = endpoint_id


class EndpointNotDeliverableError(AgentOrchestratorError):
    def __init__(self, workspace_id: str, endpoint_id: str, state: str):
        super().__init__(
            f"Endpoint not deliverable ({state}): "
            f"workspace={workspace_id}, endpoint={endpoint_id}"
        )
        self.workspace_id = workspace_id
        self.endpoint_id = endpoint_id
        self.state = state


class WorkspaceMismatchError(AgentOrchestratorError):
    def __init__(self, expected_workspace_id: str, endpoint_id: str):
        super().__init__(
            f"Endpoint {endpoint_id} does not belong to workspace {expected_workspace_id}"
        )
        self.expected_workspace_id = expected_workspace_id
        self.endpoint_id = endpoint_id
