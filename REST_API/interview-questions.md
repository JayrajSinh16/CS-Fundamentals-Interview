# Interview Questions Bank

Short model answers for quick revision. Each answer links to the page that covers the topic in depth.

## Fundamentals

1. **Q: Explain REST constraints. Which ones are most often compromised in practice and why?**
   **A:** There are six: client-server, statelessness, cacheability, a uniform interface (resource identifiers, manipulation through representations, self-descriptive messages, hypermedia), a layered system, and optional code on demand. The ones most often compromised:
   - **Hypermedia (HATEOAS).** Most "REST" APIs are documented out of band and clients hard-code URLs (Richardson level 2).
   - **Statelessness.** Server-side sessions and sticky load balancing are common.
   - **Cacheability.** Responses ship without `Cache-Control`/`ETag`, or reads are done with POST.

   The usual reasons are convenience, client tooling built around fixed URLs, and the extra work of doing it properly. Deep dive: [REST Principles](./rest-principles.md).

2. **Q: REST vs SOAP vs GraphQL: what are the trade-offs and when do you choose each?**
   **A:**
   - **SOAP** wraps XML in an envelope with a WSDL contract and WS-* standards (security, reliable messaging, transactions). It is strict and heavy, and is still found in enterprise and legacy integrations.
   - **REST** exposes resources through HTTP methods, usually as JSON, and gets HTTP caching and simple tooling for free. It is the default for public APIs.
   - **GraphQL** offers one endpoint and a typed schema where the client picks exactly the fields it needs, which avoids over- and under-fetching for varied clients. The costs are harder HTTP caching, query-cost limits, and N+1 resolver problems.

   Deep dive: [REST vs SOAP vs GraphQL](./rest-vs-soap.md).

3. **Q: What is the difference between an API and a web service?**
   **A:** An API is any interface through which software talks to software: a library, an OS or an HTTP API. A web service is an API reached over a network using web protocols such as HTTP with REST or SOAP. Every web service is an API, but not every API is a web service. Deep dive: [API vs Web Service](./api-vs-webservice.md).

## HTTP & Design

4. **Q: Map CRUD to HTTP methods. When is POST appropriate and when is PUT?**
   **A:**
   - **Create:** `POST /orders` (the server assigns the ID and returns `201` with `Location`), or `PUT /orders/{id}` when the client chooses the ID.
   - **Read:** `GET`.
   - **Update:** `PUT` replaces the whole resource; `PATCH` changes part of it.
   - **Delete:** `DELETE`.

   PUT is idempotent and targets a known URI, so repeating it leaves the same state. POST is not idempotent and suits server-assigned IDs and actions. Deep dive: [HTTP Methods](./http-methods.md).

5. **Q: What are the common 2xx/4xx/5xx codes and when do you return each?**
   **A:**
   - **2xx:** `200` OK with a body; `201` Created with `Location`; `202` Accepted for async work; `204` No Content.
   - **4xx:**
     - `400` malformed request
     - `401` not authenticated (send `WWW-Authenticate`)
     - `403` authenticated but not allowed
     - `404` not found
     - `409` state or version conflict
     - `422` semantically invalid input
     - `429` rate limited (with `Retry-After`)
   - **5xx:** `500` unexpected server error; `502` bad upstream response; `503` unavailable or overloaded; `504` upstream timeout.

   Rule of thumb: 4xx means the client must change the request, 5xx means the server failed. Deep dive: [HTTP Status Codes](./http-status-codes.md).

6. **Q: How do you design clean resource URLs, and when do you use path vs query parameters?**
   **A:** Use nouns rather than verbs, plural collections (`/orders`, `/orders/{id}`), lowercase kebab-case, and at most one level of nesting to show ownership (`/customers/{id}/orders`). Let the HTTP method express the action. Path parameters identify a resource and are required. Query parameters are optional modifiers such as filtering, sorting, pagination and field selection: `/orders?status=paid&sort=-created_at&limit=20`. Deep dive: [URL Design](./url-design.md), [Parameters](./parameters.md).

## Security

7. **Q: Compare session cookies, JWT and OAuth 2.0. When do you choose each?**
   **A:**
   - **Session cookie.** The server keeps the state and the browser sends an opaque ID automatically. Revocation is easy, but you need CSRF protection. Best for first-party, server-rendered web apps.
   - **JWT.** A signed, self-contained token verified without a lookup. It suits APIs and microservices, but it is hard to revoke, so use short expiry plus refresh tokens.
   - **OAuth 2.0.** Not a token format but a framework for delegated authorization: a user lets a third-party app act on their behalf, typically with the authorization code flow and PKCE. The tokens it issues may be JWTs or opaque. Choose it, with OpenID Connect for login, when third parties or SSO are involved.

   Deep dive: [Authentication](./authentication.md), [JWT Tokens](./jwt-tokens.md), [OAuth 2.0](./oauth2.md), [Cookies vs Sessions](../CN/cookies-vs-sessions.md).

8. **Q: What is a CORS preflight and how do you secure CORS?**
   **A:** For a cross-origin request that is not "simple" (for example PUT/DELETE, a JSON `Content-Type`, or an `Authorization` header), the browser first sends `OPTIONS` with `Origin`, `Access-Control-Request-Method` and `Access-Control-Request-Headers`. The server answers with `Access-Control-Allow-Origin/-Methods/-Headers` and optionally `-Max-Age`. To secure it:
   - Allowlist specific origins. Never reflect an arbitrary `Origin`, and remember `*` cannot be combined with credentials.
   - Allow only the methods and headers you need.
   - Send `Vary: Origin`.

   CORS is enforced by browsers only. It is not access control, so still authenticate every request. Deep dive: [CORS](./cors.md).

9. **Q: What rate-limiting strategies are there, and which headers should you expose?**
   **A:**
   - **Fixed window:** simple, but allows bursts at window edges.
   - **Sliding window:** smoother.
   - **Token bucket:** allows bursts up to the bucket size with a steady refill. This is the most common.
   - **Leaky bucket:** smooths output to a constant rate.

   Key the limit by API key, user or IP, and keep counters in a shared store such as Redis when there are several instances. Reject with `429 Too Many Requests` plus `Retry-After`. Expose quota headers, commonly `X-RateLimit-Limit`, `X-RateLimit-Remaining` and `X-RateLimit-Reset`; an IETF draft standardises `RateLimit` fields. Deep dive: [Rate Limiting](./rate-limiting.md).

## Reliability & Scale

10. **Q: How are idempotency keys implemented on the server side?**
    **A:** The client sends a unique `Idempotency-Key` header (for example a UUID) with a non-idempotent request such as a payment. The server stores the key, scoped to the client, under a unique constraint:
    - **New key:** record it as in progress, process the request, then save the response status and body against the key, ideally in the same transaction as the business change.
    - **Completed key:** return the stored response without reprocessing.
    - **Key still in progress:** return `409`.
    - **Same key with a different payload:** detect it by comparing a request hash, and reject it.

    Expire keys after a set period, such as 24 hours. Deep dive: [Idempotency](./idempotency.md).

11. **Q: Compare cursor and offset pagination.**
    **A:**
    - **Offset/limit** (`?offset=40&limit=20`) is simple and lets you jump to any page. Deep offsets get slow because the database scans and discards rows, and inserts or deletes between requests cause skipped or duplicated items.
    - **Cursor (keyset)** (`?after=<opaque cursor>`) encodes the last seen sort key, such as `(created_at, id)`. With an index it is fast and stable, but it cannot jump to page N and total counts are expensive.

    Use cursors for feeds and large or changing datasets, and offsets for small admin tables. Deep dive: [Pagination Strategies](./pagination-strategies.md).

12. **Q: How does optimistic concurrency work with ETags, and how does that compare with version fields?**
    **A:** Both detect lost updates without locking.
    - **ETag.** The server returns an `ETag` on GET, and the client sends it back in `If-Match` on PUT/PATCH. If the resource has changed, the server rejects the write with `412 Precondition Failed`. This is HTTP-native and works with generic clients. Use `428 Precondition Required` to make `If-Match` mandatory.
    - **Version field.** A `version` column is checked in the update (`WHERE id = ? AND version = ?`) and incremented. A mismatch returns `409 Conflict`.

    The two are often combined by deriving the ETag from the version. Deep dive: [HTTP Headers](./http-headers.md).

## Advanced

13. **Q: How does caching work with Cache-Control and ETag? What is the difference between freshness and validation?**
    **A:**
    - **Freshness.** `Cache-Control: max-age=60` (`s-maxage` for shared caches) lets caches serve the response without contacting the origin until it goes stale.
    - **Validation.** Once a response is stale, or when it is marked `no-cache`, the cache revalidates with `If-None-Match` (the ETag) or `If-Modified-Since`. The server answers `304 Not Modified`, with no body, if nothing changed.

    `no-store` means never cache; `private` means browser cache only. Deep dive: [Caching & Performance](./caching-performance.md).

14. **Q: What are the benefits and practical downsides of HATEOAS?**
    **A:** Clients follow links instead of building URLs. The server can therefore change URLs and expose only the actions valid in the current state, such as a `cancel` link only while an order is cancellable. The downsides:
    - larger payloads and extra server work
    - several competing formats (HAL, JSON:API, Siren)
    - few clients actually follow links; most are coded against documentation

    Most public APIs stop at Richardson level 2. Deep dive: [HATEOAS](./hateoas.md).

15. **Q: How do you design async operations (202) and job-status endpoints?**
    **A:** For long-running work, return `202 Accepted` with a `Location` header pointing to a job resource such as `/jobs/{id}`. `GET /jobs/{id}` reports the status (pending, running, succeeded or failed) and progress. When the job finishes, it links to the result, or answers `303 See Other` pointing to the created resource. Send `Retry-After` to pace polling, or offer webhooks so clients do not have to poll. Deep dive: [Async Operations](./async-operations.md), [Webhooks](./webhooks.md).

## Testing & Ops

16. **Q: What is the difference between contract testing and integration testing, and what is OpenAPI's role?**
    **A:** Integration tests run the real service against real dependencies. They give high confidence but are slow and brittle. Contract tests check, in isolation, that provider and consumer agree on request and response shapes. They are either consumer-driven (for example Pact) or schema-based (validating responses against the OpenAPI spec). OpenAPI is the machine-readable contract: it drives documentation, client SDKs and mocks, request/response validation in CI, and breaking-change detection by diffing specs. Deep dive: [API Testing](./api-testing.md), [API Documentation](./api-documentation.md), [Mock APIs](./mock-apis.md).

17. **Q: What are the basics of monitoring APIs with SLIs and SLOs, and of alerting?**
    **A:**
    - **SLIs** measure what users experience: availability (the share of non-5xx responses), latency percentiles (p95/p99, not averages), error rate, throughput and saturation.
    - **SLOs** set a target for an SLI over a window, such as "99.9% of requests succeed over 30 days". The remaining 0.1% is the error budget.
    - **Alerting:** alert on user-facing symptoms and on how fast the error budget is burning, not on every CPU spike. Page for a fast burn and open a ticket for a slow one.

    Deep dive: [API Monitoring](./api-monitoring.md).
