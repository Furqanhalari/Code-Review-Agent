# Security Review Guide

## Input Validation
- Never trust user input — validate and sanitize before use.
- Use parameterized queries; never concatenate SQL strings.
- Escape or encode output to prevent XSS.

## Secrets and Credentials
- Do not hardcode API keys, passwords, or tokens.
- Load secrets from environment variables.
- Ensure secrets are not logged or returned in error messages.

## Authentication and Authorization
- Verify the caller is authenticated before sensitive operations.
- Check authorization for every resource access, not just at the entry point.
- Use secure session handling (HTTP-only cookies, short expiry).

## Common Vulnerabilities
- SQL injection via unsanitized queries.
- Command injection via shell calls with user input.
- Path traversal when building file paths from user input.
- Insecure deserialization of untrusted data.

## Dependencies
- Pin dependency versions where possible.
- Avoid importing unnecessary packages that expand the attack surface.
