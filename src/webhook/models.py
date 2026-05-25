"""Webhook endpoint and delivery models."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, Optional


class EndpointState(str, Enum):
    ENABLED = "enabled"
    DISABLED = "disabled"
    REVOKED = "revoked"
    EXPIRED = "expired"


class DeliveryStatus(str, Enum):
    PENDING = "pending"
    DELIVERED = "delivered"
    FAILED = "failed"
    PERMANENTLY_FAILED = "permanently_failed"
    REJECTED = "rejected"


PUBLIC_DELIVERY_FIELDS = frozenset(
    {
        "delivery_id",
        "endpoint_id",
        "workspace_id",
        "event_type",
        "status",
        "idempotency_key",
    }
)


@dataclass
class Endpoint:
    endpoint_id: str
    workspace_id: str
    url: str
    state: EndpointState = EndpointState.ENABLED


@dataclass
class DeliveryRecord:
    delivery_id: str
    endpoint_id: str
    workspace_id: str
    event_type: str
    status: DeliveryStatus
    idempotency_key: str
    payload: Dict[str, Any] = field(default_factory=dict)
    _internal_queue: Optional[str] = field(default=None, repr=False)
    _internal_attempts: int = field(default=0, repr=False)

    def to_public_dict(self) -> Dict[str, Any]:
        return {
            "delivery_id": self.delivery_id,
            "endpoint_id": self.endpoint_id,
            "workspace_id": self.workspace_id,
            "event_type": self.event_type,
            "status": self.status.value,
            "idempotency_key": self.idempotency_key,
            "payload": dict(self.payload),
        }


def sanitize_callback(record: DeliveryRecord) -> Dict[str, Any]:
    """Return a callback-safe view with no internal-only fields."""
    public = record.to_public_dict()
    return {key: public[key] for key in PUBLIC_DELIVERY_FIELDS if key in public}
