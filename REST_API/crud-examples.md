# Complete CRUD Operations

Standard CRUD patterns for REST APIs with examples and best practices.

## Users Resource

```http
# Create
POST /api/users
201 Created
Location: /api/users/123
{ "id": 123, "name": "Jane", "email": "jane@example.com" }

# Read (get one)
GET /api/users/123
200 OK
{ "id": 123, "name": "Jane", "email": "jane@example.com" }

# Read (list)
GET /api/users?limit=20&page=1
200 OK
{ "data": [ ... ], "pagination": { ... } }

# Update (replace)
PUT /api/users/123
200 OK
{ "id": 123, "name": "Jane Doe", "email": "jane@example.com" }

# Partial Update
PATCH /api/users/123
200 OK
{ "id": 123, "name": "Jane Doe" }

# Delete
DELETE /api/users/123
204 No Content
```

## Best Practices

- Use proper status codes and Location on create
- Validate inputs; return consistent shapes
- Support filtering/sorting/pagination on list
- ETags for concurrency control
- Idempotency for PUT/DELETE

## 🎯 Interview Questions & Answers

### Q: What are the differences between PUT and PATCH, and when should you use each?
**Answer:** `PUT` replaces the whole resource with the representation in the request, while `PATCH` applies a partial set of changes. `PUT` is idempotent by definition: sending the same body twice leaves the same state, and fields left out are typically reset to defaults or removed. `PATCH` is not guaranteed to be idempotent, since an "append item" or "increment" patch isn't, although a JSON Merge Patch, which only sets or removes values, is idempotent in practice. Use `PUT` when the client has the full representation, or to create or replace a resource at a known URI, and `PATCH` to change a few fields of a larger resource.

### Q: How do you handle partial updates safely?
**Answer:** Use `PATCH` with a defined patch format, validate the resulting resource as a whole, and protect against concurrent edits. With JSON Merge Patch (`application/merge-patch+json`, RFC 7396), sent fields are set, `null` removes a field and absent fields stay unchanged; JSON Patch (RFC 6902) uses explicit operations, including `test`. Allow-list the fields a client may change and reject attempts to modify `id`, `role` or other server-owned fields, which prevents mass assignment. Apply and validate the patch in one transaction, and require `If-Match` with the current `ETag`, so a stale update fails with `412 Precondition Failed` instead of overwriting someone else's change.

### Q: How do you design bulk CRUD endpoints?
**Answer framework:**

1. **Use a dedicated endpoint:** for example `POST /users/bulk` taking an array of items, with a documented maximum batch size.
2. **Choose the semantics:** all-or-nothing in one transaction, or independent items with partial success, and state which in the docs.
3. **Report results per item:** return each item's index, status and either its ID or an error, using `207 Multi-Status` or `200` with a summary when results are mixed.
4. **Make it retry-safe:** accept an `Idempotency-Key` for the request and client-supplied IDs or keys per item.
5. **Go async for large batches:** return `202 Accepted` with a job URL when processing would exceed normal request timeouts.

### Q: How do you prevent lost updates when clients edit the same resource concurrently?
**Answer:** Use optimistic concurrency control with conditional requests. The server returns an `ETag` or version number with each resource; the client sends it back in `If-Match` on `PUT`, `PATCH` or `DELETE`, and the server applies the change only if the current version still matches, otherwise answering `412 Precondition Failed`. The client then re-fetches, merges or asks the user, and retries. A server can make the precondition mandatory by answering `428 Precondition Required` when `If-Match` is missing. In the database, enforce the same check atomically, for example `UPDATE ... WHERE id = ? AND version = ?`.

### Q: Which HTTP headers improve the ergonomics of CRUD APIs?
**Answer:** The most useful are `Location` on `201 Created`, `ETag` with `If-Match` and `If-None-Match` for concurrency control and caching, and `Idempotency-Key` for safely retrying `POST`. `Prefer: return=minimal` or `Prefer: return=representation` (RFC 7240) lets clients choose whether a write returns the full resource. `Content-Type` and `Accept` negotiate formats, `Allow` lists valid methods on a `405` response, `Link` carries pagination links, and `Retry-After` tells clients when to retry after `429` or `503`. A request ID header such as `X-Request-Id` makes debugging and support easier.
