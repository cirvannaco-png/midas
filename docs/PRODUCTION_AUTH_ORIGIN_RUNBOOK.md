# Midas production authentication and origin runbook

## Trust boundary

- EA-to-bridge requests continue to use the existing X-API-Key contract. The key remains secret and must be rotated through the deployment provider, never committed.
- GitHub maintenance access is separate: only a short-lived GitHub Actions OIDC token can call GET /ops/health.
- The OIDC verifier pins the Midas repository and immutable repository/owner IDs, main, the protected production environment, workflow_dispatch, the exact workflow reference, issuer, RS256 signature and the audience midas-production-health.
- The token jti is consumed once in PostgreSQL. A unique primary key rejects replay across service instances; expired identifiers are purged during consumption.
- The health route is read-only. It cannot place, modify or close trades.

## Required deployment configuration

Production startup fails closed unless MIDAS_PUBLIC_ORIGIN is set to the exact bare HTTPS origin of the deployed Midas service. When Render supplies RENDER_EXTERNAL_URL, the two values must match exactly. The app also rejects untrusted Host headers and browser Origin headers, adds HSTS and standard response security headers, and only allows explicitly configured HTTPS CORS origins.

Set the same MIDAS_PUBLIC_ORIGIN as a variable in the GitHub production environment. Restrict that environment to deployments from main and require an authorized reviewer. Do not store the origin as a secret; it is not a credential. The workflow requests the OIDC token at runtime and never stores it.

Apply Alembic migration 0022 before enabling the production health workflow.

## Current Render inventory warning

The Render account currently lists midas-execution-bridge for this repository, but it is attached to the stale branch chore/migrate-latest-midas-touch2-changes, has auto-deploy disabled, and its recorded deploy failed. It is not treated as a verified production deployment. The separate midas-touch2 service belongs to a different repository and must not be reused as the canonical Midas origin without an explicit decision.

Do not configure MIDAS_PUBLIC_ORIGIN or trigger a production deploy until the canonical Midas service and origin are explicitly selected.
