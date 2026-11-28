"""Local discovery notes; caller owns storage, access control and consent."""
from dataclasses import asdict, dataclass

ROLES = {"SRE_LEADER", "PLATFORM_LEADER", "SECURITY_MANAGER", "APPLICATION_DIRECTOR", "CTO", "TECHNICAL_BUYER"}

@dataclass(frozen=True)
class DiscoveryRecord:
    organization: str
    role: str
    operational_pain: str = ""
    security_pain: str = ""
    current_tooling: str = ""
    budget_ownership: str = ""
    willingness_to_pay: str = ""
    pilot_commitment: str = ""
    procurement_requirements: str = ""
    source_reference: str = ""

    def __post_init__(self):
        if not self.organization.strip() or self.role not in ROLES: raise ValueError("Organization and valid role required")
        if any((self.operational_pain, self.security_pain, self.current_tooling, self.budget_ownership, self.willingness_to_pay, self.pilot_commitment, self.procurement_requirements)) and not self.source_reference.strip(): raise ValueError("Recorded claims require a source reference")

    def to_dict(self): return asdict(self)
