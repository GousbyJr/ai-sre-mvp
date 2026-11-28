-- Draft relational schema, compatible with SQLite and PostgreSQL. Not applied
-- automatically. Tenant identity and database RLS are not implemented here.
CREATE TABLE risk_asset (
  organization TEXT NOT NULL, environment TEXT NOT NULL, id TEXT NOT NULL,
  kind TEXT NOT NULL, owner TEXT NOT NULL, discovery_source TEXT NOT NULL,
  last_observed BIGINT NOT NULL, criticality TEXT NOT NULL,
  PRIMARY KEY (organization, environment, id)
);
CREATE TABLE risk_relationship (
  organization TEXT NOT NULL, environment TEXT NOT NULL,
  source_id TEXT NOT NULL, target_id TEXT NOT NULL, kind TEXT NOT NULL, provenance TEXT NOT NULL,
  PRIMARY KEY (organization, environment, source_id, target_id, kind),
  FOREIGN KEY (organization, environment, source_id) REFERENCES risk_asset (organization, environment, id),
  FOREIGN KEY (organization, environment, target_id) REFERENCES risk_asset (organization, environment, id)
);
CREATE TABLE risk_observation (
  organization TEXT NOT NULL, environment TEXT NOT NULL, id TEXT NOT NULL, asset_id TEXT NOT NULL,
  kind TEXT NOT NULL, source TEXT NOT NULL, evidence_reference TEXT NOT NULL,
  observed_at BIGINT NOT NULL, status TEXT NOT NULL, rule_version TEXT,
  PRIMARY KEY (organization, environment, id),
  FOREIGN KEY (organization, environment, asset_id) REFERENCES risk_asset (organization, environment, id)
);
