# Authentication & Authorization

Authentication and authorization are critical security components of REST APIs. Authentication verifies the identity of the client making the request (who you are), while authorization determines what that authenticated client is allowed to do (what you can access). Understanding various authentication methods and authorization patterns is essential for building secure APIs.

## Authentication vs Authorization

### Authentication (AuthN)
**Purpose**: Verify the identity of the user or client
**Question**: "Who are you?"

```http
# Authentication example
POST /api/auth/login
Content-Type: application/json

{
  "username": "john@example.com",
  "password": "securepassword123"
}

Response: 200 OK
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "Bearer",
  "expires_in": 3600,
  "user": {
    "id": 123,
    "name": "John Doe",
    "email": "john@example.com"
  }
}
```

### Authorization (AuthZ)
**Purpose**: Determine what the authenticated user can access
**Question**: "What are you allowed to do?"

```http
# Authorization example
GET /api/admin/users
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...

# If user doesn't have admin role
Response: 403 Forbidden
{
  "error": "insufficient_permissions",
  "message": "Admin role required to access user management",
  "required_role": "admin",
  "user_roles": ["user"]
}

# If user has admin role
Response: 200 OK
{
  "users": [...],
  "total": 150
}
```

## Authentication Methods

### 1. Bearer Token Authentication
Most common method for REST APIs, typically using JWT tokens.

```http
# Login to get token
POST /api/auth/login
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "password123"
}

Response: 200 OK
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4gRG9lIiwiaWF0IjoxNTE2MjM5MDIyfQ.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "Bearer",
  "expires_in": 3600
}

# Use token in subsequent requests
GET /api/profile
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...

Response: 200 OK
{
  "id": 123,
  "name": "John Doe",
  "email": "user@example.com",
  "roles": ["user"]
}
```

### JWT Token Structure
```json
{
  "header": {
    "alg": "HS256",
    "typ": "JWT"
  },
  "payload": {
    "sub": "123",
    "name": "John Doe",
    "email": "user@example.com",
    "roles": ["user", "editor"],
    "permissions": ["read:profile", "write:posts"],
    "iat": 1693123200,
    "exp": 1693126800,
    "iss": "https://api.example.com",
    "aud": "web-app"
  },
  "signature": "..."
}
```

### 2. API Key Authentication
Simple authentication method using pre-shared keys.

```http
# API Key in header (recommended)
GET /api/data
X-API-Key: sk_live_1234567890abcdef
Authorization: Bearer user_token_if_needed

# API Key in query parameter (less secure)
GET /api/public-data?api_key=pk_test_1234567890abcdef

# API Key in Authorization header
GET /api/data
Authorization: ApiKey sk_live_1234567890abcdef

# Response for valid API key
Response: 200 OK
X-RateLimit-Limit: 10000
X-RateLimit-Remaining: 9999
{
  "data": [...]
}

# Response for invalid API key
Response: 401 Unauthorized
{
  "error": "invalid_api_key",
  "message": "The provided API key is invalid"
}
```

### 3. Basic Authentication
Simple username/password authentication (should only be used over HTTPS).

```http
# Basic Authentication
GET /api/protected
Authorization: Basic dXNlcm5hbWU6cGFzc3dvcmQ=
# Base64 encoded "username:password"

# Response for valid credentials
Response: 200 OK
{
  "message": "Access granted",
  "user": "username"
}

# Response for invalid credentials
Response: 401 Unauthorized
WWW-Authenticate: Basic realm="API"
{
  "error": "invalid_credentials",
  "message": "Invalid username or password"
}
```

### 4. OAuth 2.0
Industry-standard authorization framework for secure API access.

```http
# Authorization Code Flow

# Step 1: Redirect user to authorization server
GET https://auth.example.com/oauth/authorize?
    response_type=code&
    client_id=your_client_id&
    redirect_uri=https://yourapp.com/callback&
    scope=read:profile write:posts&
    state=random_state_string

# Step 2: User authorizes, server redirects back
# https://yourapp.com/callback?code=auth_code_123&state=random_state_string

# Step 3: Exchange code for tokens
POST https://auth.example.com/oauth/token
Content-Type: application/x-www-form-urlencoded

grant_type=authorization_code&
code=auth_code_123&
client_id=your_client_id&
client_secret=your_client_secret&
redirect_uri=https://yourapp.com/callback

Response: 200 OK
{
  "access_token": "2YotnFZFEjr1zCsicMWpAA",
  "token_type": "Bearer",
  "expires_in": 3600,
  "refresh_token": "tGzv3JOkF0XG5Qx2TlKWIA",
  "scope": "read:profile write:posts"
}

# Step 4: Use access token for API calls
GET /api/profile
Authorization: Bearer 2YotnFZFEjr1zCsicMWpAA
```

### 5. Client Credentials Flow (Machine-to-Machine)
```http
# Service-to-service authentication
POST https://auth.example.com/oauth/token
Content-Type: application/x-www-form-urlencoded

grant_type=client_credentials&
client_id=service_client_id&
client_secret=service_client_secret&
scope=api:read api:write

Response: 200 OK
{
  "access_token": "2YotnFZFEjr1zCsicMWpAA",
  "token_type": "Bearer",
  "expires_in": 3600,
  "scope": "api:read api:write"
}

# Use token for service calls
GET /api/internal/data
Authorization: Bearer 2YotnFZFEjr1zCsicMWpAA
```

## Authorization Patterns

### 1. Role-Based Access Control (RBAC)
Users are assigned roles, and roles have permissions.

```http
# User with editor role
GET /api/posts/123
Authorization: Bearer token_with_editor_role

Response: 200 OK
{
  "id": 123,
  "title": "My Post",
  "content": "...",
  "actions": ["edit", "delete", "publish"]
}

# User with viewer role
GET /api/posts/123
Authorization: Bearer token_with_viewer_role

Response: 200 OK
{
  "id": 123,
  "title": "My Post",
  "content": "...",
  "actions": ["view"]
}

# Role hierarchy example
{
  "roles": {
    "admin": {
      "permissions": ["*"]
    },
    "editor": {
      "permissions": ["read:*", "write:posts", "write:pages", "delete:own_posts"]
    },
    "author": {
      "permissions": ["read:*", "write:own_posts", "delete:own_posts"]
    },
    "viewer": {
      "permissions": ["read:published"]
    }
  }
}
```

### 2. Attribute-Based Access Control (ABAC)
Access decisions based on attributes of user, resource, and environment.

```http
# ABAC policy evaluation
GET /api/documents/123
Authorization: Bearer token

# Server evaluates policy:
# - User attributes: department=finance, level=senior
# - Resource attributes: classification=confidential, owner=finance
# - Environment: time=business_hours, location=office_network
# - Action: read

# Policy: Allow if (user.department == resource.owner) 
#         AND (user.level >= 'senior' OR resource.classification != 'confidential')
#         AND environment.time == 'business_hours'

Response: 200 OK
{
  "id": 123,
  "title": "Financial Report Q3",
  "content": "...",
  "access_granted_because": "Department match and senior level"
}
```

### 3. Resource-Based Permissions
Permissions tied to specific resources.

```http
# Check specific resource permissions
GET /api/projects/456/permissions
Authorization: Bearer user_token

Response: 200 OK
{
  "project_id": 456,
  "user_permissions": [
    "read",
    "write",
    "delete",
    "manage_members"
  ],
  "inherited_from": [
    {
      "source": "team_membership",
      "team": "development",
      "permissions": ["read", "write"]
    },
    {
      "source": "direct_assignment",
      "permissions": ["delete", "manage_members"]
    }
  ]
}

# Access resource with specific permission
POST /api/projects/456/members
Authorization: Bearer user_token
Content-Type: application/json

{
  "user_id": 789,
  "role": "contributor"
}

# Success if user has 'manage_members' permission
Response: 201 Created
```

### 4. Scope-Based Authorization
OAuth-style scopes for fine-grained permissions.

```http
# Token with specific scopes
{
  "access_token": "...",
  "scopes": [
    "read:profile",
    "write:posts", 
    "read:posts",
    "delete:own_posts",
    "admin:users"
  ]
}

# API enforces scopes
GET /api/profile
Authorization: Bearer token_with_read_profile_scope
# Requires: read:profile scope

POST /api/posts
Authorization: Bearer token_with_write_posts_scope
# Requires: write:posts scope

DELETE /api/users/123
Authorization: Bearer token_without_admin_scope
Response: 403 Forbidden
{
  "error": "insufficient_scope",
  "message": "This operation requires 'admin:users' scope",
  "required_scopes": ["admin:users"],
  "available_scopes": ["read:profile", "write:posts", "read:posts", "delete:own_posts"]
}
```

## Token Management

### Token Refresh Flow
```http
# Access token expires
GET /api/protected
Authorization: Bearer expired_access_token

Response: 401 Unauthorized
{
  "error": "token_expired",
  "message": "Access token has expired"
}

# Use refresh token to get new access token
POST /api/auth/refresh
Content-Type: application/json

{
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}

Response: 200 OK
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "Bearer",
  "expires_in": 3600,
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}

# Retry original request with new token
GET /api/protected
Authorization: Bearer new_access_token

Response: 200 OK
```

### Token Revocation
```http
# Revoke access token
POST /api/auth/revoke
Content-Type: application/json
Authorization: Bearer token_to_revoke

{
  "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type_hint": "access_token"
}

Response: 200 OK
{
  "message": "Token revoked successfully"
}

# Revoke all user sessions
POST /api/auth/revoke-all
Authorization: Bearer current_token

Response: 200 OK
{
  "message": "All tokens revoked",
  "revoked_sessions": 5
}
```

### Token Introspection
```http
# Check token validity and get metadata
POST /api/auth/introspect
Content-Type: application/x-www-form-urlencoded
Authorization: Basic Y2xpZW50X2lkOmNsaWVudF9zZWNyZXQ=

token=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...

Response: 200 OK
{
  "active": true,
  "client_id": "web_app",
  "username": "john@example.com",
  "scope": "read:profile write:posts",
  "exp": 1693126800,
  "iat": 1693123200,
  "sub": "123",
  "aud": "api.example.com"
}
```

## Security Best Practices

### 1. Secure Token Storage
```javascript
// Client-side token storage options

// Most secure: Memory only (lost on page refresh)
class TokenManager {
  constructor() {
    this.accessToken = null;
  }
  
  setToken(token) {
    this.accessToken = token;
  }
  
  getToken() {
    return this.accessToken;
  }
}

// Moderate security: sessionStorage (lost on tab close)
sessionStorage.setItem('access_token', token);
const token = sessionStorage.getItem('access_token');

// Less secure: localStorage (persists until manually cleared)
localStorage.setItem('access_token', token);

// Most secure for refresh tokens: httpOnly cookies
// Set by server, not accessible to JavaScript
Set-Cookie: refresh_token=abc123; HttpOnly; Secure; SameSite=Strict; Max-Age=604800
```

### 2. Token Validation
```http
# Server validates tokens on each request
GET /api/protected
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...

# Server checks:
# 1. Token signature validity
# 2. Token expiration
# 3. Token not in revocation list
# 4. Required scopes/permissions
# 5. Issuer and audience claims

# Invalid token response
Response: 401 Unauthorized
WWW-Authenticate: Bearer error="invalid_token", error_description="Token signature is invalid"

# Expired token response
Response: 401 Unauthorized
WWW-Authenticate: Bearer error="invalid_token", error_description="Token has expired"

# Insufficient permissions
Response: 403 Forbidden
{
  "error": "insufficient_permissions",
  "required_permissions": ["admin:users"],
  "user_permissions": ["user:profile"]
}
```

### 3. Rate Limiting by Authentication
```http
# Different rate limits for different auth levels
GET /api/data
X-API-Key: public_key

Response: 200 OK
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 99
X-RateLimit-Window: 3600

GET /api/data
Authorization: Bearer premium_user_token

Response: 200 OK
X-RateLimit-Limit: 10000
X-RateLimit-Remaining: 9999
X-RateLimit-Window: 3600

# Rate limit exceeded
Response: 429 Too Many Requests
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 0
X-RateLimit-Reset: 1693126800
Retry-After: 3600
```

## Multi-Factor Authentication (MFA)

### MFA Challenge Flow
```http
# Initial login
POST /api/auth/login
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "password123"
}

Response: 202 Accepted
{
  "challenge_required": true,
  "challenge_type": "totp",
  "challenge_token": "temp_token_abc123",
  "message": "Please provide your TOTP code"
}

# Submit MFA challenge
POST /api/auth/challenge
Content-Type: application/json

{
  "challenge_token": "temp_token_abc123",
  "challenge_type": "totp",
  "code": "123456"
}

Response: 200 OK
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "Bearer",
  "expires_in": 3600,
  "mfa_verified": true
}
```

### Backup Codes
```http
# Generate backup codes
POST /api/auth/mfa/backup-codes
Authorization: Bearer user_token

Response: 200 OK
{
  "backup_codes": [
    "12345678",
    "87654321",
    "11111111",
    "22222222"
  ],
  "message": "Store these codes securely. Each can only be used once."
}

# Use backup code
POST /api/auth/challenge
Content-Type: application/json

{
  "challenge_token": "temp_token_abc123",
  "challenge_type": "backup_code",
  "code": "12345678"
}

Response: 200 OK
{
  "access_token": "...",
  "backup_code_used": "12345678",
  "remaining_backup_codes": 3
}
```

## Error Handling

### Authentication Errors
```http
# Missing authentication
GET /api/protected

Response: 401 Unauthorized
WWW-Authenticate: Bearer realm="api"
{
  "error": "authentication_required",
  "message": "This endpoint requires authentication",
  "auth_url": "/api/auth/login"
}

# Invalid credentials
POST /api/auth/login
{
  "email": "user@example.com",
  "password": "wrong_password"
}

Response: 401 Unauthorized
{
  "error": "invalid_credentials",
  "message": "Invalid email or password",
  "login_attempts_remaining": 2
}

# Account locked
POST /api/auth/login
{
  "email": "locked@example.com",
  "password": "password123"
}

Response: 423 Locked
{
  "error": "account_locked",
  "message": "Account locked due to too many failed login attempts",
  "unlock_time": "2025-08-27T12:00:00Z",
  "contact_support": "support@example.com"
}
```

### Authorization Errors
```http
# Insufficient permissions
DELETE /api/admin/users/123
Authorization: Bearer regular_user_token

Response: 403 Forbidden
{
  "error": "insufficient_permissions",
  "message": "Admin role required for this operation",
  "required_role": "admin",
  "user_roles": ["user"],
  "contact_admin": "admin@example.com"
}

# Resource not owned by user
DELETE /api/posts/456
Authorization: Bearer user_token

Response: 403 Forbidden
{
  "error": "resource_not_owned",
  "message": "You can only delete your own posts",
  "resource_owner": "other_user_id",
  "your_id": "current_user_id"
}
```

## 🎯 Interview Questions & Answers

### Q: What's the difference between authentication and authorization?
**Answer:** Authentication establishes who the caller is; authorization decides what that authenticated caller is allowed to do. Authentication checks a credential such as a password, token, API key or client certificate, and failure returns `401 Unauthorized`, which despite its name means "not authenticated". Authorization then checks roles, scopes, attributes or ownership for the specific action and resource, and failure returns `403 Forbidden`. Authentication comes first, but passing it grants nothing by itself: a logged-in user reading another user's order is an authorization bug, and Broken Object Level Authorization tops the OWASP API Security Top 10.

### Q: Why is Bearer token authentication preferred over Basic authentication?
**Answer:** Bearer tokens avoid sending the user's password on every request: the password is used once at login, and afterwards the client sends a scoped, expiring token that can be revoked without a password change. Basic authentication sends base64-encoded, not encrypted, credentials with every call, so anything that sees one request sees the real password, and the client must keep the password around. Token-based schemes also support MFA, single sign-on and delegated access through OAuth and OpenID Connect. The trade-off is that anyone holding a bearer token can use it, so it still needs TLS, short lifetimes and careful storage.

### Q: How do JWT tokens work and what are their advantages?
**Answer:** A JWT is three base64url-encoded parts, a header, a payload of claims and a signature, joined by dots; the issuer signs it and any service with the right key can verify it without a database lookup. The header names the algorithm, the payload carries claims such as `sub`, `iss`, `aud`, `exp` and scopes, and the signature (HMAC, RSA or ECDSA) proves the claims were not changed. The advantages are stateless validation, easy horizontal scaling and use across services. The payload is only encoded, not encrypted, so it must not hold secrets, and a JWT stays valid until `exp` unless you add server-side revocation state.

### Q: What's the difference between access tokens and refresh tokens?
**Answer:** An access token is a short-lived credential sent to the API on every call, while a refresh token is a longer-lived credential sent only to the authorization server to obtain new access tokens. Access tokens typically last minutes, so a leaked one expires quickly. Refresh tokens may last hours to weeks, so they need stronger protection: `HttpOnly` cookies or secure device storage, rotation on every use and reuse detection; OAuth 2.1 requires refresh tokens for public clients to be rotated or sender-constrained. Revoking the refresh token ends the session once the current access token expires.

### Q: How do you implement role-based access control in APIs?
**Answer framework:**

1. **Define permissions, then roles:** list fine-grained permissions such as `posts:write`, and group them into roles such as `viewer`, `editor` and `admin`.
2. **Assign roles centrally:** store assignments per user, often per tenant or organisation, and decide whether tokens carry roles as claims or services look them up so changes take effect promptly.
3. **Check permissions, not role names:** each endpoint declares the permission it needs, enforced in middleware with deny-by-default.
4. **Add ownership checks:** RBAC alone does not stop a user editing someone else's post, so also check the object's owner or tenant.
5. **Return the right status:** `401` when unauthenticated, `403` when authenticated but lacking permission, and log the denial.

### Q: What are OAuth 2.0 scopes and how are they used?
**Answer:** Scopes are strings that limit what an access token may do, such as `read:profile` or `write:posts`, requested by the client and approved by the user and the authorization server. The client lists them in the `scope` parameter of the authorization request, the user sees them on the consent screen, and the issued token records the granted scopes, which may be fewer than requested. The API checks the required scope on each endpoint and returns `403` with `error="insufficient_scope"` when it is missing. Scopes cap delegated access; they do not replace the API's own checks of what the user may do.

### Q: How should you handle token expiration in client applications?
**Answer:** Refresh the access token shortly before it expires, or when a request fails with `401` and `error="invalid_token"`, then retry the original request once; if the refresh fails, send the user to log in again. Use `expires_in` from the token response to schedule the refresh with a small margin for clock skew. Make concurrent requests share a single in-flight refresh, so a burst of `401` responses does not trigger several refreshes and break refresh-token rotation. Never retry endlessly, and don't treat `403` as expiry: it means the token is valid but lacks permission.

### Q: What security considerations apply to API keys?
**Answer:** An API key is a long-lived bearer secret that usually identifies an application rather than a user, so it must stay secret, be scoped narrowly and be easy to rotate. Send keys over HTTPS in a header, never in URLs, which leak into logs and browser history. Store them hashed, add a visible prefix for identification, and show the full value only once. Issue separate least-privilege keys per environment and integration, allow two active keys during rotation, rate limit per key, and scan repositories for leaks. A key shipped in a browser or mobile app is public, so it can identify the app but must not authorize anything sensitive.

### Q: How do you implement proper session management in stateless APIs?
**Answer:** Keep API servers stateless by carrying session information in signed, short-lived access tokens, and keep a small amount of server-side state for refresh tokens and revocation. A typical design issues a 5–15 minute JWT access token plus a rotating refresh token recorded server-side and tied to a session, so sessions can be listed, ended and audited. Logout and "sign out everywhere" revoke the refresh tokens, and a deny-list or per-user revocation timestamp covers access tokens that must stop working immediately. Enforce idle and absolute session timeouts, and require re-authentication for sensitive actions.

### Q: What's the best way to handle authorization for hierarchical resources?
**Answer framework:**

1. **Model the hierarchy explicitly:** for example organisation → project → task, with each resource storing its parent so access can be resolved.
2. **Inherit permissions downward:** a role on a project applies to its tasks unless overridden; resolve it by walking up the chain or with a relationship-based model (ReBAC), as described in Google's Zanzibar paper and implemented by tools such as OpenFGA.
3. **Check the whole path:** for `/projects/{p}/tasks/{t}`, verify that the task belongs to the project and that the user can access it; never trust the parent ID in the URL alone.
4. **Filter lists in the query:** restrict list queries to resources the user can reach in the database instead of loading everything and filtering in memory.
5. **Cache carefully:** cache permission decisions briefly and invalidate them when memberships or roles change.
