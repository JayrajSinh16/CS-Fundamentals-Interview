# CORS Handling

Cross-Origin Resource Sharing (CORS) controls which origins can call your API from browsers.

## Basics

- Preflight: Browser sends OPTIONS with Access-Control-Request-Method/Headers
- Server responds with Access-Control-Allow-* headers
- Simple requests (GET/POST with simple headers) may skip preflight

## Example

```http
# Preflight
OPTIONS /api/users
Origin: https://app.example.com
Access-Control-Request-Method: POST
Access-Control-Request-Headers: Authorization, Content-Type

204 No Content
Access-Control-Allow-Origin: https://app.example.com
Access-Control-Allow-Methods: GET, POST, PUT, PATCH, DELETE
Access-Control-Allow-Headers: Authorization, Content-Type
Access-Control-Allow-Credentials: true
Access-Control-Max-Age: 86400

# Actual request
POST /api/users
Origin: https://app.example.com
Authorization: Bearer eyJ...
Content-Type: application/json

201 Created
Access-Control-Allow-Origin: https://app.example.com
Access-Control-Allow-Credentials: true
```

## Best Practices

- Don’t use wildcard with credentials; list allowed origins
- Cache preflight with Max-Age
- Validate allowed methods and headers strictly
- Return Vary: Origin for proxies/CDNs

## Common Pitfalls

- Missing OPTIONS route handling
- Mismatch in allowed headers vs actual headers
- Allowing all origins blindly

## 🎯 Interview Questions & Answers

### Q: How does the CORS preflight work?
**Answer:** Before a cross-origin request that is not "simple", the browser sends an `OPTIONS` request with `Origin`, `Access-Control-Request-Method` and `Access-Control-Request-Headers`, and sends the real request only if the response allows it. A preflight is needed for methods other than `GET`, `HEAD` and `POST`, for non-safelisted headers such as `Authorization`, and for a `Content-Type` other than form data or `text/plain`, so JSON requests trigger one. The server replies with `Access-Control-Allow-Origin`, `-Methods`, `-Headers` and optionally `-Credentials` and `-Max-Age`. The browser caches the result for up to `Max-Age` seconds, subject to its own cap.

### Q: Why should you avoid `Access-Control-Allow-Origin: *` when using cookies?
**Answer:** Because browsers refuse it: for a credentialed request (cookies, HTTP authentication or client certificates), the CORS rules forbid `*`, so the response must name the exact origin and include `Access-Control-Allow-Credentials: true`. The rule exists because a wildcard with credentials would let any website make requests as the logged-in user and read the private responses. The dangerous workaround is to echo back whatever `Origin` arrives, which has the same effect as the wildcard. Instead, check the origin against an allow-list, echo it only when it matches, and send `Vary: Origin`.

### Q: How do you configure CORS dynamically per tenant?
**Answer framework:**

1. **Store allowed origins per tenant:** keep a list of exact origins (scheme, host and port) in tenant configuration, validated when it is saved.
2. **Match on each request:** identify the tenant from the host, path or API key, compare the request's `Origin` with that tenant's list by exact string match, and cache the lookup.
3. **Echo only on a match:** return that origin in `Access-Control-Allow-Origin`, plus the tenant's allowed credentials, methods and headers; on no match, omit the CORS headers.
4. **Send `Vary: Origin`:** so CDNs and proxies don't serve one tenant's CORS headers to another.
5. **Answer preflights before authentication:** browsers send `OPTIONS` preflights without credentials, so they must not require them.

### Q: Which CORS headers must the server send back?
**Answer:** Every allowed cross-origin response must carry `Access-Control-Allow-Origin` with the requesting origin (or `*` for public, non-credentialed resources), plus `Access-Control-Allow-Credentials: true` when cookies are used. A preflight response must also send `Access-Control-Allow-Methods` covering the requested method and `Access-Control-Allow-Headers` covering every header listed in `Access-Control-Request-Headers`; `Access-Control-Max-Age` is optional. To let JavaScript read response headers beyond the safelisted ones, such as `ETag` or `X-RateLimit-Remaining`, list them in `Access-Control-Expose-Headers`. Add `Vary: Origin` whenever the value depends on the origin.

### Q: How do you debug CORS issues in the browser?
**Answer framework:**

1. **Read the console error:** it names the missing or mismatched header, for example "No 'Access-Control-Allow-Origin' header is present".
2. **Inspect the Network tab:** find the `OPTIONS` preflight and check that it returned 2xx with the right headers, then check the actual request; make sure the filter shows all request types.
3. **Compare values exactly:** the allowed origin must match scheme, host and port, and the allowed headers must include every header the request sends.
4. **Reproduce with curl:** send `OPTIONS` with `Origin` and `Access-Control-Request-*` headers to see the server's raw response without the browser.
5. **Check error paths:** CORS headers are often missing on `401`, `404` or `500` responses, or stripped by a proxy or CDN, so a server error shows up as a CORS error.
