# OAuth 2.0

OAuth 2.0 is an authorization framework enabling delegated access. Users grant an application limited access to resources without sharing credentials.

## Core Roles

- Resource Owner: End-user
- Client: Application requesting access
- Authorization Server: Issues tokens
- Resource Server: API accepting tokens

## Grants (Flows)

- Authorization Code + PKCE (public clients like SPAs/mobile)
- Client Credentials (machine-to-machine)
- Refresh Token (obtain new access tokens)
- Device Code (TVs/consoles)

## Authorization Code + PKCE

```http
# 1) Client initiates
GET https://auth.example.com/authorize?response_type=code&client_id=app&redirect_uri=https://app/cb&scope=read%20write&code_challenge=...&code_challenge_method=S256

# 2) User authenticates and consents
# 3) Redirect with code
GET https://app/cb?code=abc

# 4) Exchange code for tokens
POST https://auth.example.com/token
Content-Type: application/x-www-form-urlencoded

grant_type=authorization_code&code=abc&redirect_uri=https://app/cb&code_verifier=...

200 OK
{
  "access_token": "eyJ...",
  "expires_in": 3600,
  "refresh_token": "def...",
  "token_type": "Bearer",
  "scope": "read write"
}
```

## Scopes and Consent

- Design scopes per resource/action: read:users, write:posts
- Show clear consent screens; log consents

## Token Introspection and Revocation

- Introspection endpoint for opaque tokens
- Revocation endpoint for access/refresh tokens

## Security Tips

- Use PKCE for public clients, always HTTPS
- Rotate refresh tokens; detect reuse
- Limit scope and lifetime
- Use state and nonce to prevent CSRF/replay

## 🎯 Interview Questions & Answers

### Q: Which OAuth flow should a mobile app use, and why?
**Answer:** A mobile app should use the Authorization Code flow with PKCE, run in the system browser, because it is a public client that cannot keep a secret. Anything shipped in the app binary can be extracted, so a client secret protects nothing. PKCE binds the authorization code to a one-time `code_verifier` that only this app instance knows, so an intercepted code, for example through a hijacked custom URI scheme, cannot be redeemed. Using the system browser or an in-app browser tab instead of a web view keeps the password away from the app and enables single sign-on (RFC 8252). The implicit and password grants are deprecated.

### Q: How do PKCE and `state` improve security?
**Answer:** PKCE stops a stolen authorization code from being redeemed, and `state` stops an attacker from injecting their own authorization response into the user's session (CSRF). With PKCE the client creates a random `code_verifier`, sends its SHA-256 hash as `code_challenge` in the authorization request, and must present the verifier when exchanging the code, so only the client that started the flow can finish it. `state` is an unguessable value tied to the user's session that the client checks on the redirect. RFC 9700 notes that PKCE also prevents CSRF when the server enforces it, but `state` remains common.

### Q: How does token introspection compare with local JWT validation?
**Answer:** Introspection asks the authorization server whether a token is active, while JWT validation checks the signature and claims locally. Introspection (RFC 7662) works with opaque tokens, reflects revocation immediately and keeps token contents private, but adds a network call, latency and a runtime dependency on the authorization server, so results are often cached briefly. Local JWT validation is fast and scales across many services using the published JWKS, but a revoked token keeps working until it expires. Many systems validate JWTs locally for most requests and introspect for high-risk operations.

### Q: How do you design granular scopes?
**Answer framework:**

1. **Model resource and action:** name scopes like `read:orders` and `write:orders`, coarse enough that users understand the consent screen.
2. **Separate dangerous actions:** give deletes, payments and admin operations their own scopes so ordinary tokens never carry them.
3. **Request least privilege:** clients ask only for the scopes they need, and ask for more incrementally when a feature first needs them.
4. **Treat scopes as a cap:** a scope limits what a token may do on the user's behalf; the API must still check the user's own permissions and object ownership.
5. **Enforce and document per endpoint:** return `403` with `error="insufficient_scope"` in `WWW-Authenticate` (RFC 6750) when a scope is missing.

### Q: How would you revoke tokens across microservices?
**Answer framework:**

1. **Keep access tokens short-lived:** a few minutes bounds how long a revoked JWT keeps working.
2. **Revoke at the source:** call the authorization server's revocation endpoint (RFC 7009) to end the refresh token or session, so no new access tokens are issued.
3. **Propagate revocation events:** publish the token `jti`, session ID or user ID on a message bus; the gateway or services keep a deny-list in a shared cache such as Redis until the token's `exp`.
4. **Centralise the check:** let the API gateway introspect or consult the deny-list so individual services stay simple, or use opaque tokens with introspection for sensitive APIs.
5. **Rotate signing keys after a compromise:** removing a key from the JWKS invalidates every token signed with it.
