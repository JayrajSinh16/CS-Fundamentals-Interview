# Path vs Query Parameters

Choosing between path and query parameters affects URL semantics, cacheability, and clarity. Use them consistently to convey meaning.

## Quick Rules

- Path parameters: Identify a specific resource or hierarchical segment
- Query parameters: Filter, sort, paginate, or modify the representation

## Examples

```http
# Path parameters (resource identity)
GET /users/{userId}
GET /users/{userId}/orders/{orderId}
GET /stores/{storeId}/products

# Query parameters (representation controls)
GET /users?role=admin&active=true
GET /products?category=books&sort=price&order=asc&limit=20&page=2
GET /orders?from=2025-01-01&to=2025-01-31&status=shipped
```

## Edge Cases

- Search endpoints can be top-level: GET /search?q=laptop
- Complex filters: prefer query params or POST /search with body when filters are complex
- Composite IDs: either use path segments or a canonical encoded id

## Cacheability

- Both can be cached, but CDNs often cache path-based URLs by default
- Ensure query param whitelisting in CDN to prevent cache fragmentation

## Validation

- Path params: validate presence, type, format (UUID, numeric)
- Query params: validate ranges, enumerations, and defaults

## 🎯 Interview Questions & Answers

### Q: When should you use path parameters versus query parameters?
**Answer:** Use path parameters to identify a resource, and query parameters to filter, sort, paginate or shape its representation. `/users/{userId}/orders/{orderId}` names one specific order, while `/orders?status=shipped&sort=-created_at&limit=20` narrows a collection. A useful test: if removing the value would make the URL point to a different resource, or to none, it belongs in the path; if the URL still identifies the same resource or collection, it is a query parameter. Optional values should almost always be query parameters.

### Q: How do query parameters affect caching?
**Answer:** HTTP caches key responses on at least the method and the full target URI, query string included, so every distinct query string becomes a separate cache entry. Reordered parameters (`?a=1&b=2` vs `?b=2&a=1`), tracking parameters such as `utm_source` and high-cardinality values fragment the cache and lower the hit rate. Normalize parameter order, allowlist in the CDN cache key only the parameters that change the response, and check the CDN's defaults, because some ignore query strings unless configured and would serve one filter's results for another. A query string does not make a response uncacheable; `Cache-Control` decides that.

### Q: How do you represent actions in REST paths?
**Answer:** Prefer expressing an action as a state change or as a new resource, and fall back to a POST on a verb sub-resource only when that does not fit. Publishing an article can be `PATCH /articles/42` with `{"status": "published"}`, and transferring money can be `POST /transfers`, which creates a transfer resource with its own ID and status. For genuinely procedural operations, `POST /orders/42/cancel` or Google's custom-method style `POST /orders/42:cancel` are accepted conventions. Never put actions behind GET, because GET is defined as safe and may be prefetched, cached or retried.

### Q: How do you design complex filtering?
**Answer framework:**

1. **Simple equality:** use plain query parameters such as `?status=active&category=books`, with comma-separated lists for "any of" (`?status=active,pending`).
2. **Operators:** choose one consistent syntax for ranges and comparisons, such as `?price[gte]=100&price[lt]=500` or `?created_after=2025-01-01`, and use it on every endpoint.
3. **Allowlist and limits:** allow filtering only on documented, indexed fields, validate types and values, and cap the number of filters and the page size.
4. **Very complex queries:** move nested AND/OR logic into `POST /products/search` with a JSON body, or adopt a standard syntax such as OData `$filter`.
5. **Safety:** map filters to parameterized queries; never concatenate filter values into SQL.

### Q: How do you validate and document parameters in OpenAPI?
**Answer:** Declare every parameter under `parameters` with its location (`in: path`, `query`, `header` or `cookie`), a `schema`, and whether it is `required`; path parameters must always be `required: true`. Express constraints in the schema with `type`, `format: uuid`, `enum`, `minimum` and `maximum`, `pattern` and `default`, and add a `description` and an `example`. Define shared parameters such as `limit` and `cursor` once under `components/parameters` and reference them with `$ref`. Then enforce the same spec at runtime with request-validation middleware or generated code, so the documentation and the validation cannot drift apart.
