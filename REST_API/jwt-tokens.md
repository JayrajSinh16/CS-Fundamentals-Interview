# JWT & Token-Based Authentication

JSON Web Tokens (JWT) are a compact way to transmit claims between parties securely. Commonly used for stateless API authentication.

## Structure

- Header: alg, typ
- Payload: claims (sub, iss, exp, iat, scopes)
- Signature: HMAC/RSASSA over header.payload

Example JWT (header.payload.signature):
```json
{
  "alg": "RS256",
  "typ": "JWT"
}
.
{
  "iss": "https://auth.example.com",
  "sub": "user_123",
  "aud": "api://default",
  "exp": 1693140000,
  "scope": "read:users write:posts",
  "roles": ["user"]
}
```

## Using JWTs

```http
# Login to obtain tokens
POST /auth/login
{
  "username": "john@example.com",
  "password": "secret"
}

200 OK
{
  "access_token": "eyJ...",
  "token_type": "Bearer",
  "expires_in": 3600,
  "refresh_token": "def..."
}

# Call API with token
GET /api/profile
Authorization: Bearer eyJ...
```

## Validation Checklist

- Verify signature with correct algorithm
- Check exp, nbf, iat, iss, aud
- Enforce scopes/roles per endpoint
- Handle token revocation/blacklist if needed

## Refresh Tokens

- Keep long-lived refresh tokens secure (HttpOnly cookies)
- Rotate on each use; revoke on anomaly
- Scope refresh tokens narrowly

## Best Practices

- Prefer asymmetric signing (RS256) in distributed systems
- Short-lived access tokens (5–15 min)
- Store tokens securely (never in localStorage if possible)
- Implement token introspection for opaque tokens

## 🎯 Interview Questions & Answers

### Q: How do you validate a JWT on the server?
**Answer framework:**

1. **Pin the algorithm:** accept only the algorithms you expect, such as `RS256`, reject `none`, and never let the token header decide how it is verified.
2. **Verify the signature:** pick the key by `kid` from your trusted JWKS or configuration, never from a URL inside the token (`jku`, `x5u`) unless that URL is allow-listed.
3. **Check time claims:** `exp` must be in the future and `nbf`, if present, in the past, with a small clock-skew allowance.
4. **Check issuer and audience:** `iss` must equal the expected issuer and `aud` must include this API.
5. **Authorize the request:** enforce the scopes or roles the endpoint needs, and check a deny-list if you support early revocation.
6. **Use a maintained library:** don't hand-roll parsing or signature checks.

### Q: What lifetimes and storage should you use for access tokens and refresh tokens?
**Answer:** Access tokens should be short-lived, typically 5–15 minutes and rarely over an hour, while refresh tokens last hours to weeks, bounded by an idle timeout and an absolute session limit. The access token travels on every API call, so a short life limits the damage of a leak. The refresh token goes only to the authorization server, so it can be stored more carefully: in an `HttpOnly`, `Secure`, `SameSite` cookie scoped to the refresh path in browsers, or in the Keychain or Keystore on mobile. Keep access tokens in memory rather than `localStorage`, and rotate refresh tokens on each use.

### Q: How do you implement logout with stateless JWTs?
**Answer:** You cannot invalidate a stateless JWT itself, so logout means revoking the refresh token and either letting the short-lived access token expire or adding a little server-side state. On logout, clear the client's tokens and cookies and revoke the refresh token so no new access tokens can be issued. If access must end at once, add the token's `jti` to a deny-list kept until its `exp`, or store a per-user "reject tokens issued before" timestamp and compare `iat` against it. Either adds a lookup, which is the price of instant revocation; short access-token lifetimes keep the deny-list small.

### Q: What is the risk of `alg=none`, and how do you prevent it?
**Answer:** `"alg": "none"` marks a JWT as unsigned, so a verifier that trusts the header accepts a forged token with any claims, such as another user's `sub` or an admin role. Several early JWT libraries had this flaw. Prevent it by configuring the verifier with an explicit allow-list of algorithms and keys, rejecting `none` and empty signatures, and never letting the token header decide how it is verified. The same rule blocks algorithm confusion, where an attacker switches `RS256` to `HS256` so the server uses its public key as an HMAC secret. Keep JWT libraries up to date.

### Q: When should you choose opaque tokens over JWTs?
**Answer:** Choose opaque tokens when you need immediate revocation, want to keep token contents hidden from clients, or have few enough services that an introspection call per request is affordable. An opaque token is a random reference that the resource server looks up in a store or checks through the introspection endpoint (RFC 7662), so revocation takes effect at once and the client learns nothing from the token. JWTs suit distributed systems where many services validate tokens locally without a network hop. A common hybrid gives external clients opaque tokens and has the API gateway swap them for short-lived internal JWTs.
