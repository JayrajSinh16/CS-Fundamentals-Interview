# Bulk Operations

Bulk endpoints improve efficiency by handling multiple items in one request.

## Patterns

- Bulk create: POST /items/bulk
- Bulk update: PATCH /items/bulk
- Bulk delete: DELETE /items/bulk (body with ids or via query)

## Example

```http
POST /api/users/bulk
Content-Type: application/json

{
  "users": [
    { "name": "A", "email": "a@example.com" },
    { "name": "B", "email": "b@example.com" },
    { "name": "", "email": "invalid" }
  ]
}

207 Multi-Status
{
  "summary": { "total": 3, "successful": 2, "failed": 1 },
  "results": [
    { "index": 0, "status": 201, "id": 1 },
    { "index": 1, "status": 201, "id": 2 },
    { "index": 2, "status": 400, "error": { "field": "name", "code": "required" } }
  ]
}
```

## Considerations

- Transactional semantics (all-or-nothing vs per-item)
- Partial success reporting (207)
- Limits per request
- Idempotency keys per item

## 🎯 Interview Questions & Answers

### Q: How do you design idempotent bulk operations?
**Answer:** Make retries safe both for the whole request and for individual items. Accept an `Idempotency-Key` for the batch and store its full result, so a retry after a timeout returns the original per-item results instead of reprocessing; reject a reused key whose body differs. Also give each item a stable client-supplied ID or natural key, so items can be deduplicated or upserted even when a client splits or resubmits batches differently. Prefer operations that are idempotent by nature, such as upserts or "set status to X", over ones like "increment by 1". Per-item results let the client resubmit only the failures.

### Q: When should a bulk endpoint return 200 vs 207?
**Answer:** Use `207 Multi-Status` when items can succeed or fail independently and the body carries a status per item; use a single status when the batch has one outcome, such as `201` when everything was created or `400` or `422` when an all-or-nothing batch is rejected. `207` comes from WebDAV (RFC 4918), whose multistatus body is XML, so `207` with JSON is a common convention rather than a standard, and some clients treat any `2xx` as full success. That is why many APIs return `200` with per-item results and a summary instead. Whichever you choose, document it and make clients check each item's status.

### Q: How do you handle validation and transactions in bulk operations?
**Answer:** Validate the request's structure and limits first, then validate each item, and choose explicitly between all-or-nothing and per-item semantics. Reject the whole request early for structural problems such as invalid JSON, too many items (`400` or `422`) or an oversized body (`413`). For all-or-nothing, validate every item before writing, apply them in one database transaction, and return all item errors together if any fail. For partial success, process each item or small chunk in its own transaction and report per-item results. Keep transactions short, because very large ones hold locks and time out, so big imports should run as async jobs.

### Q: How do you paginate bulk input, and what batching strategies work well?
**Answer:** Bulk input isn't paginated like a response; instead, cap the batch size and have clients split large inputs into chunks or upload them for asynchronous processing. Publish a maximum item count and payload size, reject larger requests, and let clients send chunks sequentially or with limited concurrency, each with its own idempotency key. For very large inputs, use an import job: the client uploads a file such as NDJSON or CSV, often through a pre-signed URL, the API returns `202 Accepted` with a job URL, and workers process it in chunks with progress and resumable checkpoints. Tune chunk size to balance per-request overhead against timeouts and memory.

### Q: How do you stream large bulk results?
**Answer:** Return results incrementally instead of building one large JSON array in memory. A common format is newline-delimited JSON (`application/x-ndjson`), with one item's result per line, sent with chunked transfer encoding over HTTP/1.1 or as a stream over HTTP/2; Server-Sent Events also work for progress updates. For very large or long-running jobs, process asynchronously and expose results as a paginated resource such as `GET /jobs/{id}/results?cursor=...` or as a file behind a signed URL. Because the status code is sent before streaming starts, report per-item errors and a final summary inside the stream, and let clients resume from the last item received.
