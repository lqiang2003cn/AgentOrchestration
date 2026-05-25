"""Webhook delivery state machine with pre-delivery endpoint validation."""

from collections import deque
from typing import Any, Callable, Deque, Dict, Optional
from uuid import uuid4

from src.webhook.errors import EndpointNotDeliverableError
from src.webhook.models import DeliveryRecord, DeliveryStatus, sanitize_callback
from src.webhook.registry import EndpointRegistry


DispatchFn = Callable[[DeliveryRecord], None]


class DeliveryState:
    """Manages queued webhook deliveries with endpoint validation at execution time."""

    def __init__(
        self,
        registry: EndpointRegistry,
        dispatch_fn: Optional[DispatchFn] = None,
        max_retries: int = 3,
    ) -> None:
        self._registry = registry
        self._dispatch_fn = dispatch_fn or (lambda _record: None)
        self._max_retries = max_retries
        self._queue: Deque[DeliveryRecord] = deque()
        self._records: Dict[str, DeliveryRecord] = {}
        self._idempotency_index: Dict[str, str] = {}

    def enqueue(
        self,
        workspace_id: str,
        endpoint_id: str,
        event_type: str,
        payload: Dict[str, Any],
        idempotency_key: str,
    ) -> DeliveryRecord:
        """Queue an event for delivery. Endpoint state is re-checked at execution."""
        self._registry.assert_deliverable(workspace_id, endpoint_id)

        existing_id = self._idempotency_index.get(idempotency_key)
        if existing_id is not None:
            return self._records[existing_id]

        record = DeliveryRecord(
            delivery_id=str(uuid4()),
            endpoint_id=endpoint_id,
            workspace_id=workspace_id,
            event_type=event_type,
            status=DeliveryStatus.PENDING,
            idempotency_key=idempotency_key,
            payload=dict(payload),
            _internal_queue="webhook",
            _internal_attempts=0,
        )
        self._records[record.delivery_id] = record
        self._idempotency_index[idempotency_key] = record.delivery_id
        self._queue.append(record)
        return record

    def process_next(self) -> Optional[DeliveryRecord]:
        """Deliver the next queued event, re-validating endpoint state first."""
        if not self._queue:
            return None

        record = self._queue.popleft()
        return self._execute_delivery(record)

    def retry(self, delivery_id: str) -> DeliveryRecord:
        """Retry a failed delivery, re-validating endpoint state at execution time."""
        record = self._records[delivery_id]
        if record.status in (
            DeliveryStatus.DELIVERED,
            DeliveryStatus.PERMANENTLY_FAILED,
            DeliveryStatus.REJECTED,
        ):
            return record

        return self._execute_delivery(record, is_retry=True)

    def get_public_record(self, delivery_id: str) -> Dict[str, Any]:
        return self._records[delivery_id].to_public_dict()

    def get_callback(self, delivery_id: str) -> Dict[str, Any]:
        return sanitize_callback(self._records[delivery_id])

    def _execute_delivery(
        self, record: DeliveryRecord, is_retry: bool = False
    ) -> DeliveryRecord:
        try:
            self._registry.assert_deliverable(record.workspace_id, record.endpoint_id)
        except EndpointNotDeliverableError:
            record.status = DeliveryStatus.PERMANENTLY_FAILED
            record._internal_attempts += 1
            return record

        record._internal_attempts += 1
        try:
            self._dispatch_fn(record)
        except Exception:
            record.status = DeliveryStatus.FAILED
            if is_retry and record._internal_attempts >= self._max_retries:
                record.status = DeliveryStatus.PERMANENTLY_FAILED
            return record

        record.status = DeliveryStatus.DELIVERED
        return record

    def pending_count(self) -> int:
        return len(self._queue)
