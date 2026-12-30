# Threat model for the synthetic pilot

The webhook, upstream data and model output are untrusted. Pydantic validates expected fields and lengths. Parameterized queries, timestamp guards and unique IDs limit replay effects. A forged newer event can still replace a legitimate record. Require a signed webhook with replay protection, request size limits and network controls before exposing it.

Messages can contain prompt injection. The model receives no tools. A constrained schema, deterministic team map and human sign-off bound its authority. P1 bypasses the provider. Never treat a generated draft as verified policy.

Accepted risk for the isolated synthetic demo only — any local user can read tickets and submit decisions. The integration lead owns this risk until demo teardown. Require SSO, authorization, agent identity in the audit log and CSRF controls before a shared pilot. Separate databases by customer and replace the default database owner with a restricted runtime role.

Application logs omit bodies and redact email patterns. Restrict infrastructure logs and exception access. Keep secrets outside Git and rotate on exposure. Encrypt production storage and backups. Erasure matches sender addresses and cannot find every free-text reference. The privacy lead must review exports, historical aliases and provider retention.
