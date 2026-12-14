# HTTP Methods & CRUD Mapping

HTTP methods define the action to be performed on a resource. Each method has specific semantics and should be used consistently to create predictable, RESTful APIs. Understanding proper CRUD mapping and method properties is essential for API design interviews.

## HTTP Methods Overview

### Safe and Idempotent Properties
- **Safe**: Method doesn't modify server state (no side effects)
- **Idempotent**: Multiple identical requests have the same effect as a single request

| Method | Safe | Idempotent | Cacheable | Request Body | Response Body |
|--------|------|------------|-----------|--------------|---------------|
| GET | ✅ | ✅ | ✅ | Optional | ✅ |
| POST | ❌ | ❌ | ❌ | ✅ | ✅ |
| PUT | ❌ | ✅ | ❌ | ✅ | ✅ |
| PATCH | ❌ | ❌ | ❌ | ✅ | ✅ |
| DELETE | ❌ | ✅ | ❌ | Optional | Optional |
| HEAD | ✅ | ✅ | ✅ | ❌ | ❌ |
| OPTIONS | ✅ | ✅ | ❌ | Optional | ✅ |

## Detailed Method Descriptions

### GET - Retrieve Resource
**Purpose**: Retrieve representation of a resource
**CRUD**: Read
**Safe**: Yes | **Idempotent**: Yes

```http
# Get single resource
GET /api/users/123
Accept: application/json

Response: 200 OK
{
  "id": 123,
  "name": "John Doe",
  "email": "john@example.com",
  "created_at": "2025-08-27T10:00:00Z"
}

# Get collection with filtering
GET /api/users?status=active&role=developer&page=1&limit=10

Response: 200 OK
{
  "data": [
    {"id": 123, "name": "John Doe"},
    {"id": 124, "name": "Jane Smith"}
  ],
  "pagination": {
    "page": 1,
    "limit": 10,
    "total": 25,
    "pages": 3
  },
  "filters": {
    "status": "active",
    "role": "developer"
  }
}
```

### POST - Create Resource
**Purpose**: Create new resource or perform action
**CRUD**: Create
**Safe**: No | **Idempotent**: No

```http
# Create new user
POST /api/users
Content-Type: application/json

{
  "name": "John Doe",
  "email": "john@example.com",
  "role": "developer"
}

Response: 201 Created
Location: /api/users/123
{
  "id": 123,
  "name": "John Doe",
  "email": "john@example.com",
  "role": "developer",
  "created_at": "2025-08-27T10:30:00Z"
}

# Create nested resource
POST /api/users/123/posts
Content-Type: application/json

{
  "title": "My First Blog Post",
  "content": "This is the content of my post.",
  "status": "draft"
}

Response: 201 Created
Location: /api/users/123/posts/456
```

### PUT - Update/Replace Resource
**Purpose**: Update existing resource or create if doesn't exist
**CRUD**: Update (full replacement)
**Safe**: No | **Idempotent**: Yes

```http
# Update existing user (full replacement)
PUT /api/users/123
Content-Type: application/json

{
  "name": "John Smith",
  "email": "john.smith@example.com",
  "role": "senior_developer",
  "bio": "Experienced developer"
}

Response: 200 OK
{
  "id": 123,
  "name": "John Smith",
  "email": "john.smith@example.com",
  "role": "senior_developer",
  "bio": "Experienced developer",
  "updated_at": "2025-08-27T11:00:00Z"
}

# Create resource if doesn't exist
PUT /api/users/999
Content-Type: application/json

{
  "name": "New User",
  "email": "new@example.com"
}

Response: 201 Created
Location: /api/users/999
```

### PATCH - Partial Update
**Purpose**: Apply partial modifications to resource
**CRUD**: Update (partial)
**Safe**: No | **Idempotent**: Depends on implementation

```http
# Update specific fields only
PATCH /api/users/123
Content-Type: application/json

{
  "email": "newemail@example.com",
  "role": "lead_developer"
}

Response: 200 OK
{
  "id": 123,
  "name": "John Smith",  # Unchanged
  "email": "newemail@example.com",  # Updated
  "role": "lead_developer",  # Updated
  "bio": "Experienced developer",  # Unchanged
  "updated_at": "2025-08-27T11:15:00Z"
}

# JSON Patch format (RFC 6902)
PATCH /api/users/123
Content-Type: application/json-patch+json

[
  { "op": "replace", "path": "/email", "value": "new@example.com" },
  { "op": "add", "path": "/phone", "value": "+1234567890" },
  { "op": "remove", "path": "/bio" }
]
```

### DELETE - Remove Resource
**Purpose**: Remove resource
**CRUD**: Delete
**Safe**: No | **Idempotent**: Yes

```http
# Delete specific resource
DELETE /api/users/123

Response: 204 No Content

# Delete with confirmation
DELETE /api/users/123?confirm=true

Response: 200 OK
{
  "message": "User deleted successfully",
  "deleted_at": "2025-08-27T11:30:00Z"
}

# Soft delete
DELETE /api/users/123

Response: 200 OK
{
  "id": 123,
  "status": "deleted",
  "deleted_at": "2025-08-27T11:30:00Z"
}
```

### HEAD - Metadata Only
**Purpose**: Get response headers without body
**Safe**: Yes | **Idempotent**: Yes

```http
# Check if resource exists and get metadata
HEAD /api/users/123

Response: 200 OK
Content-Type: application/json
Content-Length: 245
Last-Modified: Wed, 27 Aug 2025 11:00:00 GMT
ETag: "abc123"
```

### OPTIONS - Discover Capabilities
**Purpose**: Get allowed methods and capabilities
**Safe**: Yes | **Idempotent**: Yes

```http
# Discover allowed methods
OPTIONS /api/users/123

Response: 200 OK
Allow: GET, PUT, PATCH, DELETE, HEAD, OPTIONS
Access-Control-Allow-Methods: GET, PUT, PATCH, DELETE
Access-Control-Allow-Headers: Content-Type, Authorization
```

## CRUD to HTTP Method Mapping

### Complete User CRUD Example

```http
# CREATE - Create new user
POST /api/users
{
  "name": "John Doe",
  "email": "john@example.com"
}
→ 201 Created

# READ - Get single user
GET /api/users/123
→ 200 OK

# READ - Get all users
GET /api/users
→ 200 OK

# UPDATE - Full replacement
PUT /api/users/123
{
  "name": "John Smith",
  "email": "john.smith@example.com"
}
→ 200 OK

# UPDATE - Partial update
PATCH /api/users/123
{
  "email": "newemail@example.com"
}
→ 200 OK

# DELETE - Remove user
DELETE /api/users/123
→ 204 No Content
```

## Advanced Method Usage

### Bulk Operations
```http
# Create multiple resources
POST /api/users/bulk
Content-Type: application/json

{
  "users": [
    {"name": "User 1", "email": "user1@example.com"},
    {"name": "User 2", "email": "user2@example.com"}
  ]
}

Response: 201 Created
{
  "created": [
    {"id": 123, "name": "User 1"},
    {"id": 124, "name": "User 2"}
  ]
}

# Update multiple resources
PATCH /api/users/bulk
Content-Type: application/json

{
  "updates": [
    {"id": 123, "role": "admin"},
    {"id": 124, "status": "inactive"}
  ]
}

Response: 200 OK
```

### Action Resources
```http
# Non-CRUD actions using POST
POST /api/users/123/activate
→ 200 OK

POST /api/users/123/send-notification
Content-Type: application/json
{
  "type": "welcome",
  "message": "Welcome to our platform!"
}
→ 200 OK

# Password reset
POST /api/users/reset-password
{
  "email": "john@example.com"
}
→ 202 Accepted
```

### Conditional Requests
```http
# Update only if not modified (using ETag)
PUT /api/users/123
If-Match: "abc123"
Content-Type: application/json

{
  "name": "Updated Name"
}

# If ETag doesn't match
Response: 412 Precondition Failed

# Delete only if unmodified since date
DELETE /api/users/123
If-Unmodified-Since: Wed, 27 Aug 2025 10:00:00 GMT
```

## Common Mistakes to Avoid

### 1. Using Wrong Methods for Actions
```http
# Wrong
GET /api/users/123/delete
POST /api/users/getAll

# Correct
DELETE /api/users/123
GET /api/users
```

### 2. Not Using Proper Status Codes
```http
# Wrong
DELETE /api/users/123
Response: 200 OK {"message": "deleted"}

# Correct
DELETE /api/users/123
Response: 204 No Content
```

### 3. Misusing PUT vs PATCH
```http
# Wrong - Using PATCH for full replacement
PATCH /api/users/123
{
  "name": "John",
  "email": "john@example.com",
  "role": "developer",
  "bio": "Full bio here"
}

# Correct - Use PUT for full replacement
PUT /api/users/123
{
  "name": "John",
  "email": "john@example.com",
  "role": "developer",
  "bio": "Full bio here"
}

# Correct - Use PATCH for partial updates
PATCH /api/users/123
{
  "role": "senior_developer"
}
```

### 4. Breaking Idempotency
```http
# Wrong - PUT should be idempotent
PUT /api/users/123
{
  "login_count": 15  # Incrementing counter breaks idempotency
}

# Correct - Use POST for non-idempotent operations
POST /api/users/123/increment-login-count
```

## cURL Examples

```bash
# GET request
curl -X GET "https://api.example.com/users/123" \
  -H "Accept: application/json" \
  -H "Authorization: Bearer token123"

# POST request
curl -X POST "https://api.example.com/users" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer token123" \
  -d '{
    "name": "John Doe",
    "email": "john@example.com"
  }'

# PUT request
curl -X PUT "https://api.example.com/users/123" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer token123" \
  -d '{
    "name": "John Smith",
    "email": "john.smith@example.com"
  }'

# PATCH request
curl -X PATCH "https://api.example.com/users/123" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer token123" \
  -d '{
    "email": "newemail@example.com"
  }'

# DELETE request
curl -X DELETE "https://api.example.com/users/123" \
  -H "Authorization: Bearer token123"

# HEAD request
curl -I "https://api.example.com/users/123" \
  -H "Authorization: Bearer token123"

# OPTIONS request
curl -X OPTIONS "https://api.example.com/users/123" \
  -H "Authorization: Bearer token123"
```

## 🎯 Interview Questions & Answers

### Q: Explain the difference between PUT and PATCH methods.
**Answer:** PUT sends a complete new representation that replaces the target resource, while PATCH sends a set of changes to apply to it. PUT is idempotent, so a retry is safe, and it can also create a resource at a client-chosen URI. PATCH is not idempotent by definition, though many PATCH operations, such as setting a field to a fixed value, are idempotent in practice. PATCH needs a patch format, typically JSON Merge Patch (`application/merge-patch+json`) or JSON Patch (`application/json-patch+json`), and saves bandwidth when only a few fields change.

### Q: Why is GET considered safe and idempotent?
**Answer:** GET is safe because its defined meaning is retrieval only: the client neither requests nor expects any change to server state. It is idempotent because every safe method is: repeating it has the same intended effect on the server as sending it once, which is no change. Idempotent does not mean identical responses, since the resource may change between calls. Servers may still log requests or update view counters, but they must not treat a GET as a request to change data, which is why crawlers, prefetchers and caches can issue GETs freely.

### Q: When would you use POST vs PUT for creating resources?
**Answer:** Use POST when the server chooses the new resource's identifier, and PUT when the client knows the exact URI it wants to create. `POST /users` lets the server assign `/users/123` and return it in `Location` with `201 Created`; `PUT /users/alice` or `PUT /files/report.pdf` creates or replaces the resource at that exact URI. Because PUT is idempotent, a retried create is safe, while a retried POST can create duplicates unless you add an idempotency key. PUT-to-create also assumes the client can generate unique IDs, such as UUIDs.

### Q: What's the purpose of the OPTIONS method?
**Answer:** OPTIONS asks the server which communication options are available for a resource, typically answered with the allowed methods in an `Allow` header. Its most common use today is the CORS preflight: before a cross-origin request that is not simple (for example one using `PUT`, `DELETE` or `Content-Type: application/json`), the browser sends OPTIONS with `Origin` and `Access-Control-Request-Method`, and the server replies with `Access-Control-Allow-*` headers. OPTIONS is safe and idempotent; its responses are not stored by HTTP caches, though browsers cache preflight results for up to `Access-Control-Max-Age` seconds.

### Q: How do you handle bulk operations in REST?
**Answer framework:**

1. **Choose the endpoint:** accept an array at a batch sub-resource such as `POST /users/bulk`, or use `PATCH` on the collection for bulk updates.
2. **Set limits:** cap the number of items per request and validate the whole payload up front.
3. **Decide on atomicity:** either all-or-nothing in one transaction, or independent items with per-item results.
4. **Report per-item results:** return each item's status, ID or error in request order, using `207 Multi-Status` or `200 OK` with a results array when some items fail.
5. **Go async for large jobs:** return `202 Accepted` with a job URL, and accept idempotency keys so retries do not duplicate items.

### Q: What makes DELETE idempotent even though it modifies state?
**Answer:** DELETE is idempotent because idempotency is about the server state after the request, not about whether the request changes state or what response it returns. The first `DELETE /users/123` removes the resource; repeating it leaves the server in the same state, with the resource still gone, so many identical requests have the same effect as one. The responses can differ: the first may return `204 No Content` and later ones `404 Not Found`, which is allowed. That is why a client can safely retry a DELETE after a timeout, unlike a POST.

### Q: How should you handle non-CRUD operations in REST?
**Answer:** Model non-CRUD operations as resources where you can, and fall back to POST on a clearly named action sub-resource where you cannot. For example, cancelling an order can be `PATCH /orders/42` with a new status or `POST /orders/42/cancellation`, sending an email can be `POST /emails`, and a calculation can be a safe `GET /shipping-quotes?weight=2&to=DE`. When a controller-style route such as `POST /users/123/activate` is clearer, use that style consistently and document it. Long-running actions should return `202 Accepted` with a job resource to poll.

### Q: What's the difference between 200 and 204 status codes for successful operations?
**Answer:** `200 OK` means success and normally carries a response body, while `204 No Content` means success with deliberately no body. Use 200 when the client needs data back, such as the updated resource after a PUT or PATCH, and 204 when there is nothing useful to return, such as after a DELETE or a settings update. A 204 response cannot contain content, but it can include headers such as `ETag`. Pick one convention per operation type and document it, because clients handle the two differently.

### Q: How do conditional requests work with HTTP methods?
**Answer:** Conditional requests add a precondition header, and the server performs the method only if the precondition holds for the resource's current version. For reads, `GET` with `If-None-Match` (an ETag) or `If-Modified-Since` returns `304 Not Modified` with no body when nothing changed, saving bandwidth. For writes, `PUT`, `PATCH` or `DELETE` with `If-Match` or `If-Unmodified-Since` succeeds only if nobody else changed the resource; otherwise the server returns `412 Precondition Failed`. This gives optimistic concurrency control and prevents lost updates, and a server can insist on it by returning `428 Precondition Required`.

### Q: Why is POST not idempotent?
**Answer:** POST is not idempotent because its meaning is defined by the target resource and usually amounts to "process this as a new submission", so each request can have a new effect. Sending `POST /orders` twice typically creates two orders with different IDs, which is why retrying after a timeout is risky and why browsers warn before resubmitting a form. You can make a specific POST endpoint safe to retry by having clients send an `Idempotency-Key` header and returning the stored result when the same key arrives again.
