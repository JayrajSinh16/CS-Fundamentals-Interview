# HTTP Status Codes

HTTP status codes indicate the result of an HTTP request. Understanding proper status code usage is crucial for building intuitive APIs and effective error handling. Status codes are grouped into five classes, each serving specific purposes in REST API communication.

## Status Code Classes

### 1xx - Informational
**Purpose**: Request received, continuing process
**Usage**: Rarely used in REST APIs

| Code | Name | Description | REST Usage |
|------|------|-------------|------------|
| 100 | Continue | Server received headers, client should send body | Large uploads (Expect: 100-continue) |
| 101 | Switching Protocols | Server switching protocols | WebSocket handshake |
| 102 | Processing | Server processing (WebDAV) | Long-running operations |

### 2xx - Success
**Purpose**: Request successfully received, understood, and accepted

| Code | Name | Description | REST Usage |
|------|------|-------------|------------|
| 200 | OK | Standard success response | GET, PUT, PATCH with data |
| 201 | Created | Resource created successfully | POST operations |
| 202 | Accepted | Request accepted for processing | Async operations |
| 204 | No Content | Success but no response body | DELETE, PUT/PATCH without data |
| 206 | Partial Content | Partial resource delivered | Range requests |

### 3xx - Redirection
**Purpose**: Further action needed to complete request

| Code | Name | Description | REST Usage |
|------|------|-------------|------------|
| 301 | Moved Permanently | Resource permanently moved | API versioning |
| 302 | Found | Resource temporarily moved | Temporary redirects |
| 304 | Not Modified | Resource not modified | Conditional requests |
| 307 | Temporary Redirect | Temporary redirect, preserve method | API maintenance |
| 308 | Permanent Redirect | Permanent redirect, preserve method | API migration |

### 4xx - Client Error
**Purpose**: Client error, bad request syntax or cannot be fulfilled

| Code | Name | Description | REST Usage |
|------|------|-------------|------------|
| 400 | Bad Request | Invalid request syntax/data | Validation errors |
| 401 | Unauthorized | Authentication required | Missing/invalid auth |
| 403 | Forbidden | Access denied | Insufficient permissions |
| 404 | Not Found | Resource not found | Invalid endpoints/IDs |
| 405 | Method Not Allowed | HTTP method not supported | Wrong method used |
| 406 | Not Acceptable | Cannot produce acceptable response | Content negotiation |
| 409 | Conflict | Request conflicts with current state | Business rule violations |
| 410 | Gone | Resource permanently deleted | Deprecated endpoints |
| 411 | Length Required | Content-Length header required | Missing content length |
| 412 | Precondition Failed | Precondition in headers failed | Conditional requests |
| 413 | Payload Too Large | Request entity too large | File upload limits |
| 415 | Unsupported Media Type | Media type not supported | Wrong content type |
| 422 | Unprocessable Entity | Semantic errors in request | Business validation |
| 429 | Too Many Requests | Rate limit exceeded | API throttling |

### 5xx - Server Error
**Purpose**: Server failed to fulfill valid request

| Code | Name | Description | REST Usage |
|------|------|-------------|------------|
| 500 | Internal Server Error | Generic server error | Unexpected errors |
| 501 | Not Implemented | Method not implemented | Unsupported features |
| 502 | Bad Gateway | Invalid response from upstream | Proxy/gateway errors |
| 503 | Service Unavailable | Server temporarily unavailable | Maintenance mode |
| 504 | Gateway Timeout | Gateway timeout | Upstream timeouts |

## Detailed Usage Examples

### 2xx Success Responses

#### 200 OK - Standard Success
```http
# GET request with data
GET /api/users/123
Response: 200 OK
Content-Type: application/json

{
  "id": 123,
  "name": "John Doe",
  "email": "john@example.com"
}

# PUT request with updated data
PUT /api/users/123
Content-Type: application/json
{
  "name": "John Smith",
  "email": "john.smith@example.com"
}

Response: 200 OK
Content-Type: application/json
{
  "id": 123,
  "name": "John Smith",
  "email": "john.smith@example.com",
  "updated_at": "2025-08-27T10:30:00Z"
}
```

#### 201 Created - Resource Creation
```http
# Create new user
POST /api/users
Content-Type: application/json

{
  "name": "Jane Doe",
  "email": "jane@example.com"
}

Response: 201 Created
Location: /api/users/124
Content-Type: application/json

{
  "id": 124,
  "name": "Jane Doe",
  "email": "jane@example.com",
  "created_at": "2025-08-27T10:45:00Z"
}
```

#### 202 Accepted - Asynchronous Processing
```http
# Start async job
POST /api/reports/generate
Content-Type: application/json

{
  "type": "sales_report",
  "period": "2025-08"
}

Response: 202 Accepted
Content-Type: application/json

{
  "job_id": "job_abc123",
  "status": "processing",
  "status_url": "/api/jobs/job_abc123",
  "estimated_completion": "2025-08-27T11:00:00Z"
}
```

#### 204 No Content - Success Without Response Data
```http
# Delete resource
DELETE /api/users/123

Response: 204 No Content

# Update without returning data
PUT /api/users/123/preferences
Content-Type: application/json

{
  "theme": "dark",
  "notifications": false
}

Response: 204 No Content
```

### 3xx Redirection Responses

#### 301 Moved Permanently - API Versioning
```http
# Old API version
GET /api/v1/users/123

Response: 301 Moved Permanently
Location: /api/v2/users/123
Content-Type: application/json

{
  "message": "API v1 is deprecated. Please use v2.",
  "new_url": "/api/v2/users/123"
}
```

#### 304 Not Modified - Conditional Requests
```http
# Request with ETag
GET /api/users/123
If-None-Match: "abc123"

Response: 304 Not Modified
ETag: "abc123"
# No response body
```

### 4xx Client Error Responses

#### 400 Bad Request - Validation Errors
```http
# Invalid request data
POST /api/users
Content-Type: application/json

{
  "name": "",
  "email": "invalid-email"
}

Response: 400 Bad Request
Content-Type: application/json

{
  "error": "validation_failed",
  "message": "Request validation failed",
  "details": [
    {
      "field": "name",
      "code": "required",
      "message": "Name is required"
    },
    {
      "field": "email",
      "code": "invalid_format",
      "message": "Email format is invalid"
    }
  ]
}
```

#### 401 Unauthorized - Authentication Required
```http
# Missing authentication
GET /api/users/123

Response: 401 Unauthorized
Content-Type: application/json
WWW-Authenticate: Bearer realm="api"

{
  "error": "authentication_required",
  "message": "Valid authentication credentials required",
  "auth_url": "/api/auth/login"
}

# Invalid token
GET /api/users/123
Authorization: Bearer invalid_token

Response: 401 Unauthorized
Content-Type: application/json

{
  "error": "invalid_token",
  "message": "The provided authentication token is invalid or expired",
  "auth_url": "/api/auth/refresh"
}
```

#### 403 Forbidden - Insufficient Permissions
```http
# Valid auth but insufficient permissions
DELETE /api/users/123
Authorization: Bearer valid_user_token

Response: 403 Forbidden
Content-Type: application/json

{
  "error": "insufficient_permissions",
  "message": "You don't have permission to delete users",
  "required_role": "admin"
}
```

#### 404 Not Found - Resource Missing
```http
# Non-existent resource
GET /api/users/999

Response: 404 Not Found
Content-Type: application/json

{
  "error": "resource_not_found",
  "message": "User with ID 999 not found",
  "resource_type": "user",
  "resource_id": "999"
}

# Non-existent endpoint
GET /api/invalid-endpoint

Response: 404 Not Found
Content-Type: application/json

{
  "error": "endpoint_not_found",
  "message": "The requested endpoint does not exist",
  "available_endpoints": "/api/docs"
}
```

#### 405 Method Not Allowed
```http
# Wrong HTTP method
POST /api/users/123

Response: 405 Method Not Allowed
Allow: GET, PUT, PATCH, DELETE
Content-Type: application/json

{
  "error": "method_not_allowed",
  "message": "POST method is not allowed for this endpoint",
  "allowed_methods": ["GET", "PUT", "PATCH", "DELETE"]
}
```

#### 409 Conflict - Business Rule Violations
```http
# Duplicate resource
POST /api/users
Content-Type: application/json

{
  "name": "John Doe",
  "email": "existing@example.com"
}

Response: 409 Conflict
Content-Type: application/json

{
  "error": "resource_conflict",
  "message": "User with this email already exists",
  "conflicting_field": "email",
  "existing_resource": "/api/users/123"
}

# State conflict
DELETE /api/orders/456
Authorization: Bearer token

Response: 409 Conflict
Content-Type: application/json

{
  "error": "invalid_state",
  "message": "Cannot delete order that has been shipped",
  "current_state": "shipped",
  "allowed_states": ["pending", "cancelled"]
}
```

#### 422 Unprocessable Entity - Semantic Errors
```http
# Valid format but business rule violations
POST /api/events
Content-Type: application/json

{
  "title": "Meeting",
  "start_date": "2025-08-27T10:00:00Z",
  "end_date": "2025-08-27T09:00:00Z"
}

Response: 422 Unprocessable Entity
Content-Type: application/json

{
  "error": "business_rule_violation",
  "message": "End date cannot be before start date",
  "violations": [
    {
      "rule": "date_range_validation",
      "message": "End date must be after start date",
      "fields": ["start_date", "end_date"]
    }
  ]
}
```

#### 429 Too Many Requests - Rate Limiting
```http
# Rate limit exceeded
GET /api/users
Authorization: Bearer token

Response: 429 Too Many Requests
Retry-After: 60
X-RateLimit-Limit: 1000
X-RateLimit-Remaining: 0
X-RateLimit-Reset: 1693123200
Content-Type: application/json

{
  "error": "rate_limit_exceeded",
  "message": "API rate limit exceeded",
  "limit": 1000,
  "window": "1 hour",
  "retry_after": 60
}
```

### 5xx Server Error Responses

#### 500 Internal Server Error
```http
# Unexpected server error
GET /api/users/123

Response: 500 Internal Server Error
Content-Type: application/json

{
  "error": "internal_server_error",
  "message": "An unexpected error occurred",
  "request_id": "req_abc123",
  "timestamp": "2025-08-27T10:30:00Z"
}
```

#### 503 Service Unavailable - Maintenance
```http
# Service maintenance
GET /api/users

Response: 503 Service Unavailable
Retry-After: 3600
Content-Type: application/json

{
  "error": "service_unavailable",
  "message": "Service temporarily unavailable for maintenance",
  "maintenance_end": "2025-08-27T12:00:00Z",
  "status_page": "https://status.example.com"
}
```

## Status Code Selection Guidelines

### Resource Operations
```http
# Creating resources
POST /api/users → 201 Created (with Location header)
POST /api/users/123/posts → 201 Created

# Reading resources
GET /api/users/123 → 200 OK (resource found)
GET /api/users/999 → 404 Not Found (resource missing)
GET /api/users → 200 OK (collection, even if empty)

# Updating resources
PUT /api/users/123 → 200 OK (updated, returning data)
PUT /api/users/123 → 204 No Content (updated, no data returned)
PATCH /api/users/123 → 200 OK (partial update with data)

# Deleting resources
DELETE /api/users/123 → 204 No Content (deleted successfully)
DELETE /api/users/999 → 404 Not Found (resource didn't exist)
```

### Error Scenarios
```http
# Authentication issues
No auth header → 401 Unauthorized
Invalid token → 401 Unauthorized
Expired token → 401 Unauthorized

# Authorization issues
Valid auth, wrong permissions → 403 Forbidden
Admin-only endpoint accessed by user → 403 Forbidden

# Request issues
Invalid JSON → 400 Bad Request
Missing required fields → 400 Bad Request
Valid format, business rule violation → 422 Unprocessable Entity

# Resource conflicts
Creating duplicate → 409 Conflict
State transition not allowed → 409 Conflict
```

## Common Mistakes to Avoid

### 1. Using Wrong Success Codes
```http
# Wrong
POST /api/users → 200 OK

# Correct
POST /api/users → 201 Created
```

### 2. Returning 200 for Errors
```http
# Wrong
POST /api/users
Response: 200 OK
{
  "success": false,
  "error": "Validation failed"
}

# Correct
POST /api/users
Response: 400 Bad Request
{
  "error": "validation_failed",
  "message": "Request validation failed"
}
```

### 3. Confusing 401 vs 403
```http
# 401 - Authentication problem
Missing or invalid credentials

# 403 - Authorization problem
Valid credentials but insufficient permissions
```

### 4. Using 404 for Business Logic Errors
```http
# Wrong
POST /api/orders/123/ship
Response: 404 Not Found (when order can't be shipped)

# Correct
POST /api/orders/123/ship
Response: 422 Unprocessable Entity (business rule violation)
```

## Error Response Format Best Practices

### Consistent Error Structure
```json
{
  "error": "error_code",
  "message": "Human-readable message",
  "details": [],
  "request_id": "req_123",
  "timestamp": "2025-08-27T10:30:00Z",
  "documentation_url": "https://docs.api.com/errors/error_code"
}
```

### Validation Error Details
```json
{
  "error": "validation_failed",
  "message": "Request validation failed",
  "details": [
    {
      "field": "email",
      "code": "invalid_format",
      "message": "Email must be a valid email address",
      "rejected_value": "invalid-email"
    }
  ]
}
```

## 🎯 Interview Questions & Answers

### Q: When should you use 201 vs 200 for successful requests?
**Answer:** Use `201 Created` when the request created one or more new resources, and `200 OK` for other successful requests that return content. A 201 should include a `Location` header pointing to the new resource and often returns its representation in the body. PUT returns 201 when it creates a resource at a new URI, and 200 or 204 when it replaces an existing one. Returning 200 for a POST that created something still works, but 201 tells clients and tools exactly what happened.

### Q: What's the difference between 401 and 403 status codes?
**Answer:** `401 Unauthorized` means the request lacks valid authentication credentials, while `403 Forbidden` means the server understood the request but refuses to allow it. Despite its name, 401 is about authentication: credentials are missing, invalid or expired, and the server must send a `WWW-Authenticate` header saying how to authenticate. 403 is about authorization: the client is known (or identity does not matter) but lacks permission, so resending the same credentials will not help. Some APIs return `404` instead of 403 to avoid revealing that a resource exists.

### Q: When should you use 422 instead of 400?
**Answer:** Use `422 Unprocessable Content` when the request is well-formed and uses a supported media type but its content cannot be processed, such as an end date before the start date; use `400 Bad Request` for malformed requests, such as unparseable JSON or a malformed query parameter. RFC 9110 renamed 422 from "Unprocessable Entity" and moved it into core HTTP. Practice varies: many APIs use 400 for all validation errors, which is fine if it is consistent and the body explains each error, ideally as Problem Details (RFC 9457).

### Q: How do you handle partial failures in bulk operations?
**Answer:** Report the outcome of each item separately, so the client knows exactly which items succeeded and which to retry. A common choice is `207 Multi-Status` (borrowed from WebDAV) or `200 OK` with a results array that gives each item's status code, ID or error. If any failure should cancel everything, make the operation atomic and return a single error such as `400` or `422` with per-item details. For large batches, return `202 Accepted` and expose results on a job resource. Avoid a plain `200 OK` that hides failed items.

### Q: What status code should be returned for successful DELETE operations?
**Answer:** Return `204 No Content` when the deletion succeeded and there is nothing to send back, `200 OK` when the response includes a body describing the result, and `202 Accepted` when the deletion has been queued but not yet performed. RFC 9110 allows all three. A repeated DELETE on a resource that no longer exists commonly returns `404 Not Found` (or `410 Gone` if you track deletions), which does not break idempotency because the server state is unchanged. Some APIs return 204 on repeats too, to make client retries simpler.

### Q: How should you handle rate limiting in APIs?
**Answer:** Return `429 Too Many Requests` when a client exceeds its limit, with a `Retry-After` header giving the number of seconds (or a date) to wait. Also expose the current quota on normal responses so clients can slow down before they hit the limit: many APIs use `X-RateLimit-Limit`, `X-RateLimit-Remaining` and `X-RateLimit-Reset`, and an IETF draft standardizes `RateLimit` and `RateLimit-Policy` fields. Apply limits per API key, user or IP, often with a token-bucket or sliding-window algorithm at the gateway, and expect clients to back off exponentially with jitter.

### Q: What's the purpose of 3xx status codes in REST APIs?
**Answer:** 3xx codes tell the client it must take a further step, usually following the `Location` header, to complete the request. In APIs, `301` and `308` mark permanent moves, such as a renamed endpoint, and `302` and `307` mark temporary ones; `307` and `308` guarantee the method and body are kept, which matters because clients may turn a redirected POST into a GET after `301` or `302`. `303 See Other` points to a result resource, for example when an async job finishes, and `304 Not Modified` tells the client its cached copy is still valid.

### Q: How do you indicate that a long-running operation has started?
**Answer:** Return `202 Accepted`, which means the request was accepted for processing but is not complete, together with a way to track it. The response typically includes a job or operation URL in `Location` or the body, such as `/jobs/abc123`, and optionally `Retry-After` to suggest a polling interval. The client polls `GET /jobs/abc123`; when the job finishes it reports success or failure and can point to the result, for example with `303 See Other`. Webhooks or server-sent events can replace polling. A 202 promises nothing about the outcome, so the job may still fail.

### Q: What status code should you use for validation errors?
**Answer:** Use `400 Bad Request` for requests that are malformed or fail basic validation, and many APIs use `422 Unprocessable Content` when the syntax is valid but values break semantic or business rules. An unsupported body format gets `415 Unsupported Media Type`, and a conflict with current state, such as a duplicate email, usually gets `409 Conflict`. Whatever you choose, return a machine-readable body that lists every failing field with a code and message, ideally in the Problem Details format (`application/problem+json`, RFC 9457), and never return `200 OK` with an error in the body.

### Q: How should 5xx errors be handled in production APIs?
**Answer:** Return a generic, consistent error body with a request or trace ID, and keep details such as stack traces, SQL and internal hostnames in server logs only. Use the code that matches the failure: `500` for unexpected bugs, `502` or `504` when an upstream service fails or times out, and `503` with `Retry-After` for overload or maintenance. Monitor and alert on 5xx rates. Clients should retry only idempotent requests (or POSTs with idempotency keys), using exponential backoff with jitter, and circuit breakers help avoid piling load onto a failing service.
