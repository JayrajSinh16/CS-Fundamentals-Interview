# Authentication Methods

APIs need to authenticate callers before granting access. Choose methods based on client type and risk.

## Common Methods

- API Keys: Simple, for server-to-server or public data with rate limiting
- Basic Auth: Legacy, only over HTTPS; avoid for modern APIs
- Bearer Tokens: JWT or opaque, sent in Authorization header
- OAuth 2.0: Delegated access with flows (Auth Code, Client Credentials)
- Mutual TLS: Strong client authentication via certificates

## Examples

```http
# API key (header preferred)
GET /api/data
X-API-Key: ak_live_123

# Basic Auth (base64 user:pass)
GET /api/me
Authorization: Basic am9objpzZWNyZXQ=

# Bearer token
GET /api/profile
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...

# mTLS (TLS handshake validates client cert)
GET /api/secure
# Server requires client certificate trusted by CA
```

## Choosing

- Mobile/web apps: OAuth 2.0 + PKCE; short-lived access tokens, refresh tokens
- Service-to-service: OAuth 2.0 Client Credentials or mTLS
- Internal admin tools: SSO (OIDC) with RBAC

## Best Practices

- Always use HTTPS
- Short-lived tokens; rotate keys regularly
- Store secrets securely; never in client-side code
- Scope tokens/keys to least privilege
- Provide revocation and audit trails

## 🎯 Interview Questions & Answers

### Q: When should you use API keys versus JWTs, and why?
**Answer:** Use API keys to identify a calling application, typically for server-to-server calls, public data and usage metering; use JWTs, usually as OAuth access tokens, when you need short-lived tokens that carry user identity and scopes. An API key is a long-lived opaque secret that the server looks up on each request, so revoking it is easy, but it says nothing about which user is acting. A JWT is signed and self-contained, so services can validate it without a database call, but it is hard to revoke before it expires, which is why its lifetime is kept short.

### Q: Which OAuth flows suit native apps, and which suit SPAs?
**Answer:** Both should use the Authorization Code flow with PKCE, because neither can keep a client secret; the implicit grant is deprecated. Native apps open the authorization page in the system browser or an in-app browser tab, not an embedded web view (RFC 8252), and receive the code through a claimed HTTPS link or a custom URI scheme. SPAs run the same flow in the browser, but any token held by JavaScript is exposed to XSS, so many teams add a backend-for-frontend that keeps tokens server-side and gives the browser an `HttpOnly` session cookie. Devices without a browser, such as TVs, use the Device Authorization grant.

### Q: How do you rotate and revoke tokens safely?
**Answer framework:**

1. **Keep access tokens short-lived:** 5–15 minutes limits the damage of a leak and makes revocation less urgent.
2. **Rotate refresh tokens on every use:** issue a new refresh token with each refresh and invalidate the old one; if an old one is presented again, treat it as theft and revoke the whole token family.
3. **Rotate keys with overlap:** let a client hold two valid API keys while it switches, then revoke the old one; publish a new signing key in the JWKS (identified by `kid`) before signing with it, and remove the old key only after its tokens have expired.
4. **Offer revocation:** provide a revocation endpoint (RFC 7009) and, where JWTs must stop working immediately, a deny-list keyed by `jti` or a per-user "valid after" timestamp.
5. **Audit and alert:** log issuance, rotation and revocation, and alert on refresh-token reuse.

### Q: How do you store tokens securely in browsers and mobile apps?
**Answer:** In browsers, keep tokens out of storage that JavaScript can read: put the refresh token or session in an `HttpOnly`, `Secure`, `SameSite` cookie and hold short-lived access tokens in memory, or use a backend-for-frontend so the browser never sees OAuth tokens. Any script on the page can read `localStorage`, so one XSS bug exposes everything in it. Cookies bring CSRF risk, which `SameSite` and CSRF tokens address, and a strict Content Security Policy reduces XSS. On mobile, keep tokens in the iOS Keychain or Android Keystore-backed storage, never in plain preferences or logs.

### Q: What are the pros and cons of mTLS compared with OAuth?
**Answer:** mTLS authenticates the client with an X.509 certificate during the TLS handshake, which is strong and hard to phish, but it usually identifies machines or services rather than users and is operationally heavy. Certificates must be issued, rotated and revoked, and TLS termination at a load balancer breaks it unless the proxy validates the certificate. OAuth tokens carry user identity and scopes, so they support delegated, fine-grained access, but a stolen bearer token can be replayed. The two combine well: RFC 8705 binds access tokens to the client certificate, so a stolen token is useless without the private key.
