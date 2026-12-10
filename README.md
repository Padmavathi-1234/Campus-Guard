# CAMPUSGUARD

Intelligent Campus Emergency Coordination System. Students and staff report incidents;
authorised operators verify them and publish in-app alerts; users acknowledge alerts and
operators see the responses in one place.

**Beyond Alerts. Towards Coordinated Safety.**

Entry for AWS Archathon 2026, Problem Statement 4: Campus Emergency Alert Hub
(domain: Campus Safety; category: Pub/Sub and Access Control).

## Honesty statement

- The local MVP runs without any cloud account and **does not call AWS**.
- Alerts are **in-app only**. SMS, email and push are interfaces with stub
  implementations and are not delivered.
- The AWS architecture in `docs/aws/` is **PROPOSED** and is not deployed.

## Status

Phase P0 (foundation and Docker skeleton) is in progress. Run instructions, test
commands and demo accounts are added as the phases land. See `docs/phase-reports/`.

## Documentation

- `context/` - project context, guardrails, plan, acceptance criteria, design reference
  and phase task lists (source material).
- `docs/design/DESIGN.md` - visual source of truth for the frontend.
- `docs/adr/` - architecture decision records.
- `docs/phase-reports/` - one report per phase.
- `docs/aws/` - PROPOSED AWS architecture (documentation only).

## Guardrails

Non-negotiable rules are in `context/07_GUARDRAILS.md` (G1 to G14). The guardrail
script is `scripts/check_guardrails.sh` and runs in CI on every pull request.
