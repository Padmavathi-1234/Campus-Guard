"""Disabled notification channel stubs for MVP guardrail compliance (G7, ADR-002)."""

from __future__ import annotations

from collections.abc import Sequence

from app.models import Alert, Delivery, User

_STUB_MESSAGE = "Not implemented in MVP (G7)"


class _DisabledChannelStub:
    """Base stub refusing non-in-app channels in the local MVP (G7)."""

    def send(self, alert: Alert, recipients: Sequence[User]) -> list[Delivery]:
        raise NotImplementedError(_STUB_MESSAGE)


class SMSNotifier(_DisabledChannelStub):
    """Proposed SMS notification adapter stub (not implemented in MVP)."""


class EmailNotifier(_DisabledChannelStub):
    """Proposed email notification adapter stub (not implemented in MVP)."""


class PushNotifier(_DisabledChannelStub):
    """Proposed push notification adapter stub (not implemented in MVP)."""
