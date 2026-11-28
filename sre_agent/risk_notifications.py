"""Pure routing and deduplication plan. Delivery requires an authorized adapter."""
from dataclasses import dataclass
from typing import Protocol

DESTINATIONS = {"pagerduty", "servicenow", "slack", "teams"}

@dataclass(frozen=True)
class Notification:
    organization: str
    asset: str
    category: str
    severity: str
    evidence: str

class NotificationAdapter(Protocol):
    def send(self, notification: Notification) -> None: ...

def plan(notifications: list[Notification], routing: dict[str, list[str]]) -> list[dict]:
    seen = set()
    out = []
    for item in notifications:
        if not all((item.organization, item.asset, item.category, item.severity, item.evidence)): raise ValueError("Notification requires scope and evidence")
        for destination in routing.get(item.severity, []):
            if destination not in DESTINATIONS: raise ValueError("Unsupported destination")
            key = (item.organization, item.asset, item.category, item.severity, destination)
            if key not in seen:
                seen.add(key)
                out.append({"destination": destination, "organization": item.organization, "asset": item.asset, "category": item.category, "severity": item.severity, "evidence": item.evidence, "delivery": "NOT_SENT"})
    return out
