# Caching Strategies

Caching improves performance and reduces load. Use HTTP caching headers and appropriate cache layers.

## HTTP Caching Headers

- Cache-Control: max-age, s-maxage, no-store, no-cache, private, public
- ETag / If-None-Match: revalidation via validators
- Last-Modified / If-Modified-Since: time-based validators
- Vary: content negotiation (Accept, Accept-Language, Authorization)

## Examples

```http
GET /api/users/123
If-None-Match: "W/\"etag-abc\""

304 Not Modified
ETag: "W/\"etag-abc\""
Cache-Control: max-age=600, public

# CDN-specific
Cache-Control: s-maxage=3600, stale-while-revalidate=60, stale-if-error=300
```

## Layers

- Client cache (browser)
- CDN/edge cache
- Reverse proxy (Varnish, NGINX)
- Application cache (Redis, in-memory)

## Invalidation

- Time-based expiry
- ETag revalidation
- Cache busting via versioned URLs
- Purge on write: purge related keys in app cache or CDN

## 🎯 Interview Questions & Answers

### Q: What are the differences between ETag and Last-Modified?
**Answer:** An `ETag` is an opaque identifier for a specific version of a representation, while `Last-Modified` is the time of its last change; clients revalidate them with `If-None-Match` and `If-Modified-Since` respectively. ETags are more precise, because `Last-Modified` has one-second resolution and misses two edits within the same second. ETags can be strong (byte-identical) or weak (`W/"v5"`, semantically equivalent), and strong ETags also drive `If-Match` for optimistic concurrency. `Last-Modified` is cheap when you already store an `updated_at` column. Many APIs send both; when a request carries both conditions, the server uses `If-None-Match` and ignores `If-Modified-Since`.

### Q: How do you design cache-friendly URLs?
**Answer:** Give each representation one stable, canonical URL, because caches key entries primarily on the URL (plus any headers named in `Vary`). Normalize query parameters, with a fixed order, consistent casing and no redundant defaults, so equivalent requests don't fragment the cache, and keep volatile values such as session IDs or timestamps out of URLs for shared content. For static assets, put a version or content hash in the path (`/assets/app.3f9c1a.js`) and serve it with a long `max-age` plus `immutable`; a new release then gets a new URL instead of needing a purge. Keep personalized data on separate endpoints from public data.

### Q: How do you cache authenticated responses safely?
**Answer:** Mark user-specific responses `Cache-Control: private` so only the user's own client may store them, and use `no-store` for sensitive data such as payment details. Under RFC 9111, a shared cache won't reuse a response to a request that carried `Authorization` unless the response allows it with `public`, `s-maxage` or `must-revalidate`, so add those only when the content is the same for every caller. When a CDN must cache per-tenant or per-role content, put the tenant or role in the cache key rather than relying on `Vary: Authorization`, which gives every token its own entry. Namespace server-side cache keys by user or tenant.

### Q: What are stale-while-revalidate and stale-if-error?
**Answer:** They are `Cache-Control` extensions, defined in RFC 5861, that let a cache serve a stale response for a bounded time after it expires. `stale-while-revalidate=60` lets the cache return the stale copy immediately for up to 60 seconds past expiry while it fetches a fresh one in the background, which hides revalidation latency from users. `stale-if-error=300` lets it serve the stale copy for up to 300 seconds when the origin returns a `5xx` error or can't be reached, which keeps content available during outages. Support varies: many browsers honor `stale-while-revalidate`, while `stale-if-error` is mainly honored by CDNs and proxies.

### Q: When should you choose write-through vs cache-aside caching?
**Answer:** Choose cache-aside as the general-purpose default, and write-through when data is read soon and often after it is written and you want the cache always warm. In cache-aside, the application reads from the cache, loads from the database on a miss and deletes the key on write; it is simple, survives cache outages and caches only data someone asked for, but the first read after a change is a miss. In write-through, every write updates the database and the cache together, so reads stay fast and fresh, at the cost of slower writes and caching data that may never be read. Both still need TTLs as a safety net.
