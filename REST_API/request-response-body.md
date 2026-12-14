# Request/Response Body Structure

Designing clear and consistent request/response bodies helps clients integrate quickly and reduces ambiguity.

## Request Body Design

- Use JSON objects at the top level (not arrays)
- Validate types, required fields, and formats
- Avoid nested depth > 3 if possible; split into sub-resources
- Example (create user):
```http
POST /api/users
Content-Type: application/json

{
  "name": "Jane",
  "email": "jane@example.com",
  "roles": ["user"],
  "profile": {
    "bio": "Hello",
    "timezone": "UTC"
  }
}
```

## Response Body Design

- Include resource representation plus metadata when useful
- Use consistent casing (snake_case or camelCase) across API
- Include timestamps in ISO 8601
- Example:
```http
201 Created
Location: /api/users/124

{
  "id": 124,
  "name": "Jane",
  "email": "jane@example.com",
  "roles": ["user"],
  "profile": {
    "bio": "Hello",
    "timezone": "UTC"
  },
  "created_at": "2025-08-27T10:30:00Z",
  "links": {
    "self": "/api/users/124",
    "posts": "/api/users/124/posts"
  }
}
```

## Pagination Shape

```json
{
  "data": [ /* items */ ],
  "pagination": {
    "page": 2,
    "per_page": 20,
    "total": 523,
    "total_pages": 27,
    "next": "/api/users?page=3&per_page=20",
    "prev": "/api/users?page=1&per_page=20"
  }
}
```

## Error Shape

```json
{
  "error": "validation_failed",
  "message": "Request validation failed",
  "details": [ { "field": "email", "code": "invalid_format" } ],
  "request_id": "req_abc123",
  "timestamp": "2025-08-27T10:30:00Z"
}
```

## Partial Updates

- Use PATCH with sparse field updates
- Support JSON Merge Patch or JSON Patch when needed

```http
PATCH /api/users/124
Content-Type: application/merge-patch+json

{
  "profile": { "bio": "Updated" }
}
```

## 🎯 Interview Questions & Answers

### Q: Why prefer an object rather than an array at the top level of a JSON body?
**Answer:** A top-level object can grow without breaking clients, while a bare array cannot. If `GET /users` returns `[...]`, adding pagination, totals or links later changes the type of the whole body; with `{"data": [...]}` you just add a `pagination` field next to the data. An object also gives one consistent envelope for data, metadata and errors. An older reason was JSON hijacking, where some very old browsers let a malicious page read a top-level array loaded through a script tag; modern browsers closed that hole, so extensibility is the main reason today.

### Q: Show a consistent pagination response shape.
**Answer:** Wrap every list response in the same envelope, with the items under `data` and the paging details and navigation links under their own keys, so clients can reuse one parser for every collection.

```http
HTTP/1.1 200 OK
Content-Type: application/json

{
  "data": [{"id": 21, "name": "Ana"}, {"id": 22, "name": "Ben"}],
  "pagination": {"page": 2, "per_page": 20, "total": 523, "total_pages": 27},
  "links": {"next": "/api/users?page=3&per_page=20", "prev": "/api/users?page=1&per_page=20"}
}
```

Clients should follow the `next` link rather than build URLs themselves. Cursor-based APIs replace page numbers with an opaque `next_cursor` and a `has_more` flag, and often omit `total` because counting large tables is expensive.

### Q: Compare JSON Patch and JSON Merge Patch.
**Answer:** JSON Merge Patch (RFC 7396, `application/merge-patch+json`) sends a partial document that is merged into the target, while JSON Patch (RFC 6902, `application/json-patch+json`) sends an ordered list of operations. Merge Patch is simple and readable: `{"profile": {"bio": "Updated"}}` changes one field and a `null` value deletes a field, but it cannot set a value to `null`, and it can only replace arrays whole. JSON Patch applies `add`, `remove`, `replace`, `move`, `copy` and `test` operations to JSON Pointer paths, so it can edit single array elements and make updates conditional, and the whole patch succeeds or fails together. Merge Patch suits most form-style updates; JSON Patch suits precise or array-heavy edits.

### Q: How do you design error envelopes that are readable by both machines and humans?
**Answer:** Use one error format across the whole API, ideally Problem Details (RFC 9457, `application/problem+json`), and pair a stable machine-readable identifier with a human-readable message. Its standard members are `type` (a URI that identifies the kind of error), `title`, `status`, `detail` and `instance`, and you can add extensions such as an `errors` array for field-level validation failures and a `request_id` for support. Clients branch on `type` or a code, never on message text, so messages can be reworded or translated freely. Keep the HTTP status code accurate, and never expose stack traces or internal details.

### Q: How do you embed links (HATEOAS) in responses pragmatically?
**Answer:** Add a small `links` (or `_links`) object with the URLs a client is likely to need next, rather than adopting full hypermedia everywhere. Typical entries are `self`, related resources such as `posts`, pagination links such as `next` and `prev`, and state-dependent actions, for example a `cancel` link that appears only while an order can still be cancelled. Use relation names from the IANA link relations registry where they fit, pick one convention such as HAL or JSON:API and apply it consistently, and tell clients to follow links instead of building URLs. For pagination, the `Link` header (RFC 8288) is a lightweight alternative.
