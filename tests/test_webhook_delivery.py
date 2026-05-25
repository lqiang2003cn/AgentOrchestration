import pytest

from src.webhook.delivery import DeliveryState
from src.webhook.errors import (
    EndpointNotDeliverableError,
    EndpointNotFoundError,
)
from src.webhook.models import DeliveryStatus, EndpointState, PUBLIC_DELIVERY_FIELDS
from src.webhook.registry import EndpointRegistry


@pytest.fixture
def registry():
    reg = EndpointRegistry()
    reg.register("ws-a", "ep-1", "https://example.com/hook")
    return reg


@pytest.fixture
def delivery(registry):
    dispatched = []

    def dispatch(record):
        dispatched.append(record.delivery_id)

    state = DeliveryState(registry, dispatch_fn=dispatch)
    state._dispatched = dispatched
    return state


class TestValidDelivery:
    def test_delivers_to_enabled_endpoint(self, delivery):
        record = delivery.enqueue(
            "ws-a",
            "ep-1",
            "agent.completed",
            {"task_id": "t-1"},
            idempotency_key="idem-1",
        )
        result = delivery.process_next()

        assert result is not None
        assert result.status == DeliveryStatus.DELIVERED
        assert record.delivery_id in delivery._dispatched

    def test_public_record_excludes_internal_fields(self, delivery):
        record = delivery.enqueue(
            "ws-a",
            "ep-1",
            "agent.completed",
            {"task_id": "t-1"},
            idempotency_key="idem-public",
        )
        delivery.process_next()
        public = delivery.get_public_record(record.delivery_id)

        assert "_internal_queue" not in public
        assert "_internal_attempts" not in public
        assert set(public.keys()) <= PUBLIC_DELIVERY_FIELDS | {"payload"}

    def test_callback_excludes_internal_fields(self, delivery):
        record = delivery.enqueue(
            "ws-a",
            "ep-1",
            "agent.completed",
            {"task_id": "t-1"},
            idempotency_key="idem-callback",
        )
        delivery.process_next()
        callback = delivery.get_callback(record.delivery_id)

        assert set(callback.keys()) == PUBLIC_DELIVERY_FIELDS
        assert "_internal_queue" not in callback


class TestRejectedDelivery:
    @pytest.mark.parametrize(
        "state",
        [
            EndpointState.DISABLED,
            EndpointState.REVOKED,
            EndpointState.EXPIRED,
        ],
    )
    def test_rejects_non_enabled_endpoint_at_enqueue(self, registry, state):
        registry.register("ws-a", "ep-bad", "https://example.com/bad", state=state)
        delivery = DeliveryState(registry)

        with pytest.raises(EndpointNotDeliverableError) as exc:
            delivery.enqueue(
                "ws-a",
                "ep-bad",
                "agent.completed",
                {},
                idempotency_key="idem-reject",
            )

        assert exc.value.state == state.value
        assert delivery.pending_count() == 0


class TestRetryBehavior:
    def test_retry_after_disable_is_permanently_failed(self, registry):
        dispatched = []
        delivery = DeliveryState(registry, dispatch_fn=lambda r: dispatched.append(r))

        record = delivery.enqueue(
            "ws-a",
            "ep-1",
            "agent.completed",
            {"task_id": "t-1"},
            idempotency_key="idem-retry-disable",
        )
        registry.set_state("ws-a", "ep-1", EndpointState.DISABLED)

        result = delivery.process_next()

        assert result.status == DeliveryStatus.PERMANENTLY_FAILED
        assert record.delivery_id not in dispatched
        assert delivery.pending_count() == 0

    def test_retry_revalidates_endpoint_state(self, registry):
        call_count = {"n": 0}

        def flaky_dispatch(_record):
            call_count["n"] += 1
            if call_count["n"] == 1:
                raise RuntimeError("transient failure")

        delivery = DeliveryState(registry, dispatch_fn=flaky_dispatch, max_retries=3)
        record = delivery.enqueue(
            "ws-a",
            "ep-1",
            "agent.completed",
            {},
            idempotency_key="idem-flaky",
        )
        first = delivery.process_next()
        assert first.status == DeliveryStatus.FAILED

        registry.set_state("ws-a", "ep-1", EndpointState.DISABLED)
        retry = delivery.retry(record.delivery_id)

        assert retry.status == DeliveryStatus.PERMANENTLY_FAILED
        assert call_count["n"] == 1
        assert delivery.pending_count() == 0

    def test_idempotent_enqueue_returns_same_record(self, delivery):
        first = delivery.enqueue(
            "ws-a",
            "ep-1",
            "agent.completed",
            {"v": 1},
            idempotency_key="idem-dup",
        )
        second = delivery.enqueue(
            "ws-a",
            "ep-1",
            "agent.completed",
            {"v": 2},
            idempotency_key="idem-dup",
        )

        assert first.delivery_id == second.delivery_id
        assert delivery.pending_count() == 1
        delivery.process_next()
        assert len(delivery._dispatched) == 1


class TestWorkspaceIsolation:
    def test_endpoint_not_visible_across_workspaces(self, registry):
        registry.register("ws-b", "ep-2", "https://example.com/other")
        delivery = DeliveryState(registry)

        with pytest.raises(EndpointNotFoundError):
            delivery.enqueue(
                "ws-b",
                "ep-1",
                "agent.completed",
                {},
                idempotency_key="idem-cross",
            )

    def test_delivery_scoped_to_workspace(self, registry):
        registry.register("ws-b", "ep-2", "https://example.com/other")
        delivery = DeliveryState(registry)

        record = delivery.enqueue(
            "ws-a",
            "ep-1",
            "agent.completed",
            {},
            idempotency_key="idem-scope",
        )
        delivery.process_next()

        with pytest.raises(EndpointNotFoundError):
            registry.get("ws-b", "ep-1")

        assert record.workspace_id == "ws-a"
