# REST API Principles

Brief: REST (Representational State Transfer) is an architectural style for web services in which clients act on resources, identified by URLs, through HTTP's uniform interface. This page is the networking-side summary: how REST maps onto HTTP and the network, and why its constraints matter for caching, scaling and retries. The repo's [REST API section](../REST_API/README.md) covers design, security and implementation in depth.

## Detailed Theory

### The Six Constraints
| Constraint | Meaning | Network-level payoff |
|------------|---------|----------------------|
| Client-server | UI and data storage are separated | Each side can evolve and scale independently |
| Stateless | Every request carries everything needed (auth, context); the server keeps no session between requests | Any server behind a load balancer can handle any request; easy horizontal scaling |
| Cacheable | Responses say whether and how long they can be cached | Browsers, proxies and CDNs can answer without reaching the origin |
| Uniform interface | Resources identified by URIs, manipulated through representations, self-descriptive messages, hypermedia (HATEOAS) | Generic intermediaries (caches, proxies, gateways) understand the traffic |
| Layered system | A client can't tell whether it is talking to the origin or an intermediary | CDNs, load balancers and gateways can be inserted transparently |
| Code on demand (optional) | The server may send executable code (for example JavaScript) | Rarely relied on in APIs |

### REST Over the Wire
```
Client                                        Server
  │── TCP + TLS handshake (reused via keep-alive) ──▶│
  │── GET /users/42 HTTP/1.1                      ──▶│
  │   Host: api.example.com                          │
  │   Accept: application/json                       │
  │   Authorization: Bearer <token>                  │
  │◀── HTTP/1.1 200 OK                            ───│
  │    Content-Type: application/json                │
  │    Cache-Control: private, max-age=60            │
  │    ETag: "u42-v7"                                │
  │    {"id": 42, "name": "Asha"}                    │
```
- **Resource** = noun in the URL (`/users/42`). **Representation** = format negotiated with `Accept` / `Content-Type` (JSON, XML).
- The **method** says what to do, the **status code** says what happened, and **headers** carry metadata (auth, caching, content type).

### Methods: Safe and Idempotent
| Method | Typical use | Safe | Idempotent |
|--------|-------------|------|------------|
| GET | Read a resource or collection | Yes | Yes |
| HEAD | Like GET, headers only | Yes | Yes |
| POST | Create a sub-resource or trigger an action | No | No |
| PUT | Create or fully replace at a known URL | No | Yes |
| PATCH | Partial update | No | Not guaranteed |
| DELETE | Remove a resource | No | Yes |

**Why idempotency matters on a network:** if a request times out, the client can't tell whether it was lost before or after the server acted. Idempotent requests can be retried safely. For POST, use an `Idempotency-Key` header so the server can spot duplicates ([Idempotency](../REST_API/idempotency.md)).

### How REST Uses HTTP Infrastructure
- **Caching**: GET responses with `Cache-Control`/`ETag` can be served by browsers and CDNs. `If-None-Match` revalidation returns `304 Not Modified` without a body ([CDN](./cdn.md)).
- **Statelessness and load balancing**: no server affinity is needed, so plain round-robin works ([Load Balancing](./load-balancing.md)).
- **Connection reuse**: HTTP keep-alive and HTTP/2 multiplexing avoid a new TCP and TLS handshake per call ([HTTP/HTTPS](./http-https.md)).

### REST vs RPC/gRPC vs GraphQL (transport view)
| | REST | gRPC | GraphQL |
|---|------|------|---------|
| Transport | HTTP/1.1 or HTTP/2, many URLs | HTTP/2, one path per method | Usually HTTP POST to a single endpoint |
| Payload | JSON (text) typically | Protocol Buffers (binary) | JSON |
| HTTP caching | Natural (GET + URLs) | Not with standard HTTP caches | Hard (POST, one URL); needs app-level caching |
| Best for | Public APIs, CRUD, cacheable reads | Internal service-to-service, streaming, low latency | Clients needing flexible, aggregated reads |

### Where to Go Deeper
| Topic | Page |
|-------|------|
| Constraints and Richardson maturity model | [REST Principles & Constraints](../REST_API/rest-principles.md) |
| Methods and CRUD mapping | [HTTP Methods](../REST_API/http-methods.md) |
| Status codes | [HTTP Status Codes](../REST_API/http-status-codes.md) |
| URL design | [Resource-Based URL Design](../REST_API/url-design.md) |
| Versioning | [API Versioning](../REST_API/api-versioning.md) |
| Pagination | [Pagination Strategies](../REST_API/pagination-strategies.md) |
| HATEOAS | [HATEOAS](../REST_API/hateoas.md) |
| REST vs SOAP vs GraphQL | [REST vs SOAP vs GraphQL](../REST_API/rest-vs-soap.md) |

## Interview Questions

1. **Q: What makes an API RESTful?**
   **A:** It follows REST's constraints: client-server, stateless requests, cacheable responses, a uniform interface (resources identified by URIs and manipulated through representations with standard methods), and a layered system. Code on demand is optional. In practice most "REST" APIs stop at Richardson level 2 (resources + HTTP verbs + status codes) and skip HATEOAS.

2. **Q: Why is statelessness important for scaling?**
   **A:** Each request carries its own authentication and context, so any server instance can handle it. A load balancer can then route freely, instances can be added or removed at any time, and a failed server loses no session state.

3. **Q: What is idempotency and why does it matter for retries?**
   **A:** An operation is idempotent if repeating it has the same effect as doing it once (PUT, DELETE, GET). When a network timeout hides whether the server acted, idempotent requests can simply be retried. Non-idempotent POSTs need an idempotency key so the server can deduplicate them.

4. **Q: PUT vs PATCH?**
   **A:** PUT sends the full representation and replaces the resource at that URL, so it is idempotent. PATCH sends only the changes. It is not guaranteed to be idempotent: for example, a patch that says "increment the counter" gives a different result each time.

5. **Q: How does REST take advantage of HTTP caching?**
   **A:** Reads are GETs on stable URLs, so responses carrying `Cache-Control`, `ETag` or `Last-Modified` can be cached by browsers, proxies and CDNs. Conditional requests (`If-None-Match`) let a cache revalidate and receive `304 Not Modified` without downloading the body again.

6. **Q: REST vs gRPC vs GraphQL: when would you choose each?**
   **A:** Choose REST for public, resource-oriented, cacheable APIs that any HTTP client can call. Choose gRPC for internal service-to-service calls that need low latency, binary payloads, strict schemas or streaming over HTTP/2. Choose GraphQL when clients need flexible queries that aggregate many resources in one round trip, at the cost of harder HTTP caching.

7. **Q: Which status codes would you return for create, validation error, missing resource and rate limiting?**
   **A:** `201 Created` (with a `Location` header) for a successful create. `400 Bad Request` or `422 Unprocessable Content` for validation errors. `404 Not Found` for a missing resource. `429 Too Many Requests` (optionally with `Retry-After`) for rate limiting.

8. **Q: What is HATEOAS and why is it often skipped?**
   **A:** Hypermedia as the Engine of Application State: responses include links to related actions and resources, so clients navigate the API by following links instead of hard-coding URLs. It is often skipped because most clients are written against fixed documentation, and the extra payload and tooling complexity bring little practical benefit.

## Related Topics
- [REST API section](../REST_API/README.md) - full REST design, security and implementation guide
- [HTTP/HTTPS](./http-https.md) - the protocol REST is built on
- [Load Balancing](./load-balancing.md) - why stateless services are easy to scale
- [CDN](./cdn.md) - caching REST GET responses at the edge
