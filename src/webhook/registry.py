"""Workspace-scoped webhook endpoint registry."""

from typing import Dict, Tuple

from src.webhook.errors import (
    EndpointNotDeliverableError,
    EndpointNotFoundError,
    WorkspaceMismatchError,
)
from src.webhook.models import Endpoint, EndpointState


class EndpointRegistry:
    def __init__(self) -> None:
        self._endpoints: Dict[Tuple[str, str], Endpoint] = {}

    def register(
        self,
        workspace_id: str,
        endpoint_id: str,
        url: str,
        state: EndpointState = EndpointState.ENABLED,
    ) -> Endpoint:
        endpoint = Endpoint(
            endpoint_id=endpoint_id,
            workspace_id=workspace_id,
            url=url,
            state=state,
        )
        self._endpoints[(workspace_id, endpoint_id)] = endpoint
        return endpoint

    def get(self, workspace_id: str, endpoint_id: str) -> Endpoint:
        endpoint = self._endpoints.get((workspace_id, endpoint_id))
        if endpoint is None:
            raise EndpointNotFoundError(workspace_id, endpoint_id)
        if endpoint.workspace_id != workspace_id:
            raise WorkspaceMismatchError(workspace_id, endpoint_id)
        return endpoint

    def set_state(
        self, workspace_id: str, endpoint_id: str, state: EndpointState
    ) -> Endpoint:
        endpoint = self.get(workspace_id, endpoint_id)
        endpoint.state = state
        return endpoint

    def assert_deliverable(self, workspace_id: str, endpoint_id: str) -> Endpoint:
        endpoint = self.get(workspace_id, endpoint_id)
        if endpoint.state != EndpointState.ENABLED:
            raise EndpointNotDeliverableError(
                workspace_id, endpoint_id, endpoint.state.value
            )
        return endpoint
