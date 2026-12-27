# Security foundation

## Secret management

The Django secret key and service credentials come from environment variables or the deployment secret manager. `.env` is ignored and must never be committed. Images contain no credentials.

## Production protections

Production enables secure cookies, HTTPS redirect, HSTS, strict referrer policy, nosniff, frame denial, proxy SSL handling, host validation, and explicit CSRF trusted origins. CORS has no wildcard defaults.

## API defaults

DRF uses JSON only and deny-by-default permissions. Health and OpenAPI documentation are explicitly public. Authentication and authorization are intentionally deferred to Phase 1.

## Containers and infrastructure

Application containers run as a non-root user. Development Redis and PostgreSQL ports are bound to loopback. Redis is not used as the authority for business state or permissions. S3-compatible credentials are externalized.

## Sensitive data

Logs must not contain passwords, access tokens, API secrets, payment credentials, or sensitive personal data. Health responses do not expose infrastructure details.
