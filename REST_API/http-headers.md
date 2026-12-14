# HTTP Headers in REST APIs

HTTP headers provide essential metadata about requests and responses in REST APIs. They control caching, authentication, content negotiation, CORS, and many other aspects of HTTP communication. Understanding proper header usage is crucial for building robust, secure, and efficient APIs.

## Header Categories

### Request Headers
Headers sent by clients to provide information about the request or client preferences.

### Response Headers
Headers sent by servers to provide information about the response or server capabilities.

### Representation Headers
Headers that describe the format and encoding of the message body.

### Authentication Headers
Headers used for API authentication and authorization.

## Essential HTTP Headers

### Content-Type
**Purpose**: Specifies the media type of the request/response body
**Type**: Representation header

```http
# JSON requests
POST /api/users
Content-Type: application/json

{
  "name": "John Doe",
  "email": "john@example.com"
}

# Form data
POST /api/upload
Content-Type: multipart/form-data; boundary=----formdata123

# XML requests
POST /api/data
Content-Type: application/xml

<?xml version="1.0"?>
<user>
  <name>John Doe</name>
  <email>john@example.com</email>
</user>

# URL-encoded form
POST /api/login
Content-Type: application/x-www-form-urlencoded

username=john&password=secret123
```

### Accept
**Purpose**: Specifies acceptable response media types
**Type**: Request header

```http
# Prefer JSON
GET /api/users/123
Accept: application/json

# Accept multiple formats with preferences
GET /api/users/123
Accept: application/json, application/xml;q=0.8, text/plain;q=0.5

# Accept any type
GET /api/users/123
Accept: */*

# API versioning through Accept header
GET /api/users/123
Accept: application/vnd.myapi.v2+json
```

### Authorization
**Purpose**: Contains credentials for authenticating the client
**Type**: Authentication header

```http
# Bearer token (JWT, OAuth2)
GET /api/users/123
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...

# Basic authentication
GET /api/users/123
Authorization: Basic dXNlcm5hbWU6cGFzc3dvcmQ=

# API key
GET /api/users/123
Authorization: ApiKey your-api-key-here

# Custom scheme
GET /api/users/123
Authorization: Custom token=abc123,signature=xyz789
```

### Content-Length
**Purpose**: Indicates the size of the request/response body in bytes
**Type**: Representation header

```http
POST /api/users
Content-Type: application/json
Content-Length: 85

{
  "name": "John Doe",
  "email": "john@example.com",
  "role": "developer"
}
```

### User-Agent
**Purpose**: Identifies the client application
**Type**: Request header

```http
GET /api/users
User-Agent: MyApp/1.0 (iOS 15.0; iPhone13,1)

GET /api/data
User-Agent: curl/7.68.0

GET /api/status
User-Agent: PostmanRuntime/7.29.0
```

## Caching Headers

### Cache-Control
**Purpose**: Directives for caching mechanisms
**Type**: Response header

```http
# No caching for sensitive data
GET /api/users/123/profile
Response:
Cache-Control: no-cache, no-store, must-revalidate
Pragma: no-cache
Expires: 0

# Cache for 1 hour
GET /api/public/articles
Response:
Cache-Control: public, max-age=3600

# Private cache only, revalidate
GET /api/users/123/dashboard
Response:
Cache-Control: private, max-age=300, must-revalidate

# Conditional caching
GET /api/data
Response:
Cache-Control: public, max-age=0, must-revalidate
ETag: "abc123"
Last-Modified: Wed, 27 Aug 2025 10:00:00 GMT
```

### ETag (Entity Tag)
**Purpose**: Identifier for specific version of a resource
**Type**: Response header

```http
# Server response with ETag
GET /api/users/123
Response: 200 OK
ETag: "abc123def456"
Content-Type: application/json

{
  "id": 123,
  "name": "John Doe",
  "updated_at": "2025-08-27T10:00:00Z"
}

# Client conditional request
GET /api/users/123
If-None-Match: "abc123def456"

Response: 304 Not Modified
ETag: "abc123def456"

# Update with ETag validation
PUT /api/users/123
If-Match: "abc123def456"
Content-Type: application/json

{
  "name": "John Smith"
}

# If ETag doesn't match (resource was modified)
Response: 412 Precondition Failed
```

### Last-Modified
**Purpose**: Date and time when resource was last modified
**Type**: Response header

```http
# Server response
GET /api/documents/456
Response: 200 OK
Last-Modified: Wed, 27 Aug 2025 10:00:00 GMT
Content-Type: application/json

# Conditional request
GET /api/documents/456
If-Modified-Since: Wed, 27 Aug 2025 10:00:00 GMT

Response: 304 Not Modified
Last-Modified: Wed, 27 Aug 2025 10:00:00 GMT
```

## CORS Headers

### Access-Control-Allow-Origin
**Purpose**: Specifies which origins can access the resource
**Type**: Response header

```http
# Allow specific origin
OPTIONS /api/users
Response:
Access-Control-Allow-Origin: https://myapp.com

# Allow any origin (not recommended for production)
Response:
Access-Control-Allow-Origin: *

# Dynamic origin based on request
Request:
Origin: https://trusted-app.com

Response:
Access-Control-Allow-Origin: https://trusted-app.com
Vary: Origin
```

### Access-Control-Allow-Methods
**Purpose**: Specifies allowed HTTP methods for CORS requests
**Type**: Response header

```http
OPTIONS /api/users/123
Response:
Access-Control-Allow-Methods: GET, PUT, PATCH, DELETE, OPTIONS
Access-Control-Allow-Headers: Content-Type, Authorization
Access-Control-Max-Age: 86400
```

### Access-Control-Allow-Headers
**Purpose**: Specifies allowed headers in CORS requests
**Type**: Response header

```http
# Preflight request
OPTIONS /api/users
Origin: https://myapp.com
Access-Control-Request-Method: POST
Access-Control-Request-Headers: Content-Type, Authorization, X-API-Key

# Preflight response
Response: 200 OK
Access-Control-Allow-Origin: https://myapp.com
Access-Control-Allow-Methods: GET, POST, PUT, DELETE
Access-Control-Allow-Headers: Content-Type, Authorization, X-API-Key
Access-Control-Max-Age: 3600
```

## Content Negotiation Headers

### Accept-Language
**Purpose**: Preferred languages for response
**Type**: Request header

```http
# Prefer English, accept Spanish as fallback
GET /api/content/article-123
Accept-Language: en-US,en;q=0.9,es;q=0.8

Response: 200 OK
Content-Language: en-US
Content-Type: application/json

{
  "title": "Welcome to our API",
  "content": "This is an English article..."
}
```

### Accept-Encoding
**Purpose**: Acceptable content encodings (compression)
**Type**: Request header

```http
# Client supports gzip and deflate compression
GET /api/large-dataset
Accept-Encoding: gzip, deflate, br

Response: 200 OK
Content-Encoding: gzip
Content-Type: application/json
# Response body is gzip compressed
```

### Content-Encoding
**Purpose**: Encoding applied to response body
**Type**: Response header

```http
GET /api/data
Accept-Encoding: gzip

Response: 200 OK
Content-Encoding: gzip
Content-Type: application/json
Content-Length: 1234
# Compressed JSON response
```

## Custom API Headers

### Rate Limiting Headers
```http
GET /api/users
Authorization: Bearer token123

Response: 200 OK
X-RateLimit-Limit: 1000
X-RateLimit-Remaining: 999
X-RateLimit-Reset: 1693123200
X-RateLimit-Window: 3600

# When rate limit is exceeded
Response: 429 Too Many Requests
X-RateLimit-Limit: 1000
X-RateLimit-Remaining: 0
X-RateLimit-Reset: 1693123200
Retry-After: 3600
```

### API Versioning Headers
```http
# Version in custom header
GET /api/users
X-API-Version: 2.1

# Version in Accept header
GET /api/users
Accept: application/vnd.myapi.v2+json

# Response indicates version used
Response: 200 OK
X-API-Version: 2.1
Content-Type: application/vnd.myapi.v2+json
```

### Request Tracking Headers
```http
# Client sends request ID
POST /api/users
X-Request-ID: req_abc123456
Content-Type: application/json

# Server echoes request ID
Response: 201 Created
X-Request-ID: req_abc123456
Location: /api/users/789
```

### Pagination Headers
```http
GET /api/users?page=2&limit=10

Response: 200 OK
X-Total-Count: 150
X-Page: 2
X-Per-Page: 10
X-Total-Pages: 15
Link: <https://api.example.com/users?page=1&limit=10>; rel="first",
      <https://api.example.com/users?page=1&limit=10>; rel="prev",
      <https://api.example.com/users?page=3&limit=10>; rel="next",
      <https://api.example.com/users?page=15&limit=10>; rel="last"
```

## Security Headers

### Strict-Transport-Security (HSTS)
```http
Response:
Strict-Transport-Security: max-age=31536000; includeSubDomains; preload
```

### X-Content-Type-Options
```http
Response:
X-Content-Type-Options: nosniff
```

### X-Frame-Options
```http
Response:
X-Frame-Options: DENY
```

### Content-Security-Policy
```http
Response:
Content-Security-Policy: default-src 'self'; script-src 'self' 'unsafe-inline'
```

## Conditional Request Headers

### If-Match / If-None-Match
**Purpose**: Conditional requests based on ETag
**Type**: Request header

```http
# Only update if ETag matches (preventing lost updates)
PUT /api/users/123
If-Match: "abc123"
Content-Type: application/json

{
  "name": "Updated Name"
}

# Only return if ETag doesn't match (caching)
GET /api/users/123
If-None-Match: "abc123"

Response: 304 Not Modified (if ETag matches)
```

### If-Modified-Since / If-Unmodified-Since
**Purpose**: Conditional requests based on modification date
**Type**: Request header

```http
# Only return if modified since date
GET /api/documents/456
If-Modified-Since: Wed, 27 Aug 2025 10:00:00 GMT

# Only update if not modified since date
PUT /api/documents/456
If-Unmodified-Since: Wed, 27 Aug 2025 10:00:00 GMT
```

## Location Header
**Purpose**: Indicates the URL of a created or moved resource
**Type**: Response header

```http
# Resource creation
POST /api/users
Content-Type: application/json

{
  "name": "John Doe",
  "email": "john@example.com"
}

Response: 201 Created
Location: /api/users/123
Content-Type: application/json

{
  "id": 123,
  "name": "John Doe",
  "email": "john@example.com"
}

# Resource moved
GET /api/v1/users/123

Response: 301 Moved Permanently
Location: /api/v2/users/123
```

## Header Best Practices

### 1. Use Standard Headers When Possible
```http
# Good - Standard headers
Content-Type: application/json
Authorization: Bearer token
Accept: application/json

# Avoid - Custom headers for standard purposes
X-Content-Format: json
X-Auth-Token: token
X-Response-Type: json
```

### 2. Consistent Custom Header Naming
```http
# Good - Consistent X- prefix for custom headers
X-API-Version: 2.1
X-Request-ID: req_123
X-Rate-Limit: 1000

# Good - Vendor prefix
MyCompany-API-Version: 2.1
MyCompany-Request-ID: req_123
```

### 3. Proper Content-Type Usage
```http
# Specific content types
Content-Type: application/json; charset=utf-8
Content-Type: application/xml; charset=utf-8
Content-Type: text/csv; charset=utf-8

# API versioning in content type
Content-Type: application/vnd.myapi.v1+json
Content-Type: application/vnd.myapi.user.v2+json
```

### 4. Security Headers
```http
# Always include security headers
Strict-Transport-Security: max-age=31536000
X-Content-Type-Options: nosniff
X-Frame-Options: DENY
X-XSS-Protection: 1; mode=block
```

## Common Header Mistakes

### 1. Incorrect Content-Type
```http
# Wrong - Sending JSON with wrong content type
POST /api/users
Content-Type: text/plain

{"name": "John"}

# Correct
POST /api/users
Content-Type: application/json

{"name": "John"}
```

### 2. Missing Authorization Header
```http
# Wrong - Sensitive operation without auth
DELETE /api/users/123

# Correct
DELETE /api/users/123
Authorization: Bearer valid_token
```

### 3. Ignoring Accept Header
```http
# Client request
GET /api/users/123
Accept: application/xml

# Wrong - Server ignores Accept header
Response: 200 OK
Content-Type: application/json

# Correct - Honor client preference or return 406
Response: 200 OK
Content-Type: application/xml
```

### 4. Inconsistent Header Naming
```http
# Wrong - Inconsistent naming
X-API-Version: 1.0
api-request-id: req_123
RateLimit-Remaining: 999

# Correct - Consistent naming
X-API-Version: 1.0
X-Request-ID: req_123
X-RateLimit-Remaining: 999
```

## Header Validation Examples

### Request Header Validation
```http
# Missing required Content-Type
POST /api/users
Authorization: Bearer token

{"name": "John"}

Response: 400 Bad Request
{
  "error": "missing_content_type",
  "message": "Content-Type header is required for POST requests"
}

# Unsupported Content-Type
POST /api/users
Content-Type: application/yaml

name: John

Response: 415 Unsupported Media Type
{
  "error": "unsupported_media_type",
  "message": "Content-Type 'application/yaml' is not supported",
  "supported_types": ["application/json", "application/xml"]
}
```

### Accept Header Negotiation
```http
# Client requests unsupported format
GET /api/users/123
Accept: application/yaml

Response: 406 Not Acceptable
{
  "error": "not_acceptable",
  "message": "Requested format not available",
  "available_formats": ["application/json", "application/xml"]
}
```

## 🎯 Interview Questions & Answers

### Q: What's the difference between Content-Type and Accept headers?
**Answer:** `Content-Type` describes the media type of the body actually sent in that message, while `Accept` is a request header listing the media types the client wants in the response. A client posting JSON sends `Content-Type: application/json`, and if it wants JSON back it sends `Accept: application/json`. The server uses `Content-Type` to parse the request, answering `415 Unsupported Media Type` if it cannot, and uses `Accept` to choose the response format, answering `406 Not Acceptable` or falling back to a default if nothing matches. The response then carries its own `Content-Type`.

### Q: How do you implement proper API versioning using headers?
**Answer:** Put the version either in the media type, such as `Accept: application/vnd.myapi.v2+json`, or in a dedicated header, such as `API-Version: 2`, and have the server route on it and echo the version it used. The media-type approach fits HTTP content negotiation and keeps URLs stable, while a custom header is simpler for clients. Either way, send `Vary: Accept` or `Vary: API-Version` so caches keep versions apart, define a default for requests without the header, and announce retirement with `Deprecation` and `Sunset` headers. Many teams still prefer URL versioning (`/v2/`) because it is easier to see, test and route.

### Q: Explain how ETag headers work for caching and concurrency control.
**Answer:** An `ETag` is an opaque validator the server sends with a representation, and it changes whenever that representation changes. For caching, the client stores the response and later sends `If-None-Match` with the ETag; if it still matches, the server replies `304 Not Modified` with no body. For concurrency control, the client sends `If-Match` with the ETag on PUT, PATCH or DELETE; if someone else changed the resource in the meantime, the ETag no longer matches and the server returns `412 Precondition Failed` instead of overwriting their change. Weak ETags (`W/"..."`) work for caching but never satisfy `If-Match`.

### Q: What CORS headers are needed for a cross-origin API request?
**Answer:** At minimum the response needs `Access-Control-Allow-Origin` matching the caller's origin, or `*` for public APIs that use no credentials. For non-simple requests, such as PUT or DELETE, a JSON `Content-Type` or an `Authorization` header, the browser first sends an OPTIONS preflight with `Origin`, `Access-Control-Request-Method` and `Access-Control-Request-Headers`, and the server must answer with `Access-Control-Allow-Methods` and `Access-Control-Allow-Headers`, optionally `Access-Control-Max-Age`. If cookies are sent, add `Access-Control-Allow-Credentials: true` with an explicit origin instead of `*`. Use `Access-Control-Expose-Headers` to let scripts read custom response headers, and `Vary: Origin` when the origin is echoed dynamically.

### Q: How should rate limiting information be communicated through headers?
**Answer:** Tell clients their limit, how much remains and when it resets on every response, and send `Retry-After` with `429 Too Many Requests`. The widespread convention is `X-RateLimit-Limit`, `X-RateLimit-Remaining` and `X-RateLimit-Reset`, though APIs disagree on whether the reset value is a Unix timestamp or seconds remaining, so document it. An IETF draft standardizes the same information as `RateLimit-Policy` (the quota) and `RateLimit` (the current state), which new APIs may prefer. `Retry-After` is standard (RFC 9110) and takes either seconds or an HTTP date.

### Q: What's the purpose of the Location header?
**Answer:** `Location` gives the URI of another resource the client needs: the newly created resource for `201 Created`, or the redirect target for 3xx responses. After `POST /users`, a `201` with `Location: /users/123` tells the client where the new user lives without guessing. With `301`, `302`, `307` or `308` it is where to send the request instead, with `303 See Other` it is where to fetch the result, and with `202 Accepted` many APIs use it to point to a status resource. A relative URI is allowed and is resolved against the request URL.

### Q: How do you handle content negotiation in REST APIs?
**Answer:** Read the client's `Accept`, `Accept-Language` and `Accept-Encoding` headers, pick the best representation you support using their `q` weights, and state what you chose in `Content-Type`, `Content-Language` and `Content-Encoding`. If nothing acceptable exists, return `406 Not Acceptable`, or deliberately fall back to a default such as JSON, which HTTP allows and many APIs do. Add a `Vary` header naming the negotiated headers so caches store each variant separately. For request bodies, check `Content-Type` and return `415 Unsupported Media Type` for formats you do not accept.

### Q: What security headers should always be included in API responses?
**Answer:** For JSON APIs, the OWASP REST Security Cheat Sheet recommends a baseline of `Strict-Transport-Security`, `X-Content-Type-Options: nosniff`, an accurate `Content-Type`, `Cache-Control: no-store` for sensitive data, and `Content-Security-Policy: frame-ancestors 'none'` with `X-Frame-Options: DENY` to prevent framing. Script-related CSP rules matter mainly for HTML pages rather than JSON. Do not rely on `X-XSS-Protection`: modern browsers have removed that filter, and OWASP advises leaving the header out or setting it to `0`. Also avoid revealing server details in `Server` or `X-Powered-By`.

### Q: How do conditional requests work with If-Modified-Since?
**Answer:** The client sends the `Last-Modified` date it received earlier in an `If-Modified-Since` header, and the server returns `304 Not Modified` with no body if the resource has not changed since then, or a normal `200 OK` with the new representation if it has. It applies only to GET and HEAD. Dates have one-second precision, so `ETag` with `If-None-Match` is more reliable, and when both are present the server must ignore `If-Modified-Since`. For writes, the counterpart is `If-Unmodified-Since`, which fails with `412 Precondition Failed` if the resource changed.

### Q: What's the difference between Authorization and Authentication headers?
**Answer:** There is no standard `Authentication` header: clients send credentials in the `Authorization` header, even though they are mostly used for authentication, and servers challenge clients with `WWW-Authenticate`. The naming is historical, like the status code `401 Unauthorized`, which actually means "not authenticated". A typical exchange is a `401` response with `WWW-Authenticate: Bearer realm="api"`, followed by a retry with `Authorization: Bearer <token>`. Proxies use the matching `Proxy-Authenticate` and `Proxy-Authorization` pair, and a server can send `Authentication-Info` after successful authentication.
