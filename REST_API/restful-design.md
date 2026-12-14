# RESTful vs Non-RESTful Design

Designing RESTful APIs means embracing HTTP semantics, statelessness, and resource-oriented modeling. Non-RESTful designs often drift into RPC-like patterns or misuse HTTP.

## What Makes an API RESTful?

- Resource-oriented URLs (nouns) rather than actions (verbs)
- Proper use of HTTP methods (GET, POST, PUT, PATCH, DELETE)
- Stateless server interactions
- Standard HTTP status codes
- Cacheable responses when appropriate
- Content negotiation via Accept/Content-Type
- HATEOAS (required by Fielding's definition of REST, though many practical APIs omit it)

## RESTful vs Non-RESTful Examples

- URL Design
```http
# RESTful
GET /users/123
GET /users/123/posts
POST /users

# Non-RESTful (RPC-style)
GET /getUser?id=123
POST /createUser
POST /doActionOnUser
```

- Method Semantics
```http
# RESTful
PATCH /users/123  { "email": "new@ex.com" }
DELETE /users/123

# Non-RESTful
POST /users/updateEmail  { "id":123, "email": "new@ex.com" }
GET /deleteUser?id=123
```

- Status Codes
```http
# RESTful
POST /users  -> 201 Created (Location header)
GET /users/999 -> 404 Not Found

# Non-RESTful
POST /users -> 200 OK with custom code { "status": "created" }
GET /users/999 -> 200 OK with { "error": "not found" }
```

## Anti-Patterns

- Tunneling everything through POST
- Action verbs in paths: /approveOrder, /getUser
- Ignoring HTTP cache headers and ETags
- Custom status codes in body instead of HTTP codes
- Overloaded endpoints doing many different actions

## Pragmatic REST

- It's okay to bend rules when justified (e.g., complex workflows)
- Document deviations and rationale
- Keep consistency and predictability for clients

## Migration Tips

- Introduce resource-based endpoints alongside legacy RPC routes
- Map actions to sub-resources: /orders/{id}/approval
- Use 202 Accepted + job status for long-running operations
- Add proper status codes and headers incrementally

## 🎯 Interview Questions & Answers

### Q: What makes an API RESTful in practice?
**Answer:** In practice, an API is called RESTful when it models data as resources with noun-based URLs, uses HTTP methods and status codes for their standard meanings, keeps requests stateless, and makes responses cacheable where appropriate. It also negotiates formats with `Accept` and `Content-Type` and behaves consistently across endpoints. That matches Level 2 of the Richardson Maturity Model. Strictly, Fielding's definition also requires hypermedia (HATEOAS), which many practical APIs omit, so "RESTful in practice" is a looser standard than REST as originally defined.

### Q: Show how you would refactor /createUser and /updateUser to REST.
**Answer framework:**

1. **Create:** `POST /createUser` becomes `POST /users`, which returns `201 Created` with a `Location: /users/{id}` header.
2. **Update:** `POST /updateUser` with the ID in the body becomes `PUT /users/{id}` for a full replacement or `PATCH /users/{id}` to change some fields, returning `200 OK` with the resource or `204 No Content`.
3. **Move the ID into the path:** the URL identifies the resource, and the body carries only its new state.
4. **Use proper errors:** `400` or `422` for invalid input, `404` for an unknown user and `409` for a duplicate email.
5. **Migrate safely:** keep the old routes as thin aliases to the new handlers, mark them deprecated, and remove them once traffic stops.

### Q: When would you choose RPC over REST?
**Answer:** Choose RPC when the API is mostly about actions or computations rather than resources, or when performance between internal services matters more than broad compatibility. Examples are internal microservice calls over gRPC (typed contracts, HTTP/2 streaming, low overhead), command-style operations such as `transferFunds` or `recalculateRoute` that map poorly to CRUD, and tightly coupled systems whose client and server are deployed together. REST is usually better for public APIs, browser clients and resources that benefit from HTTP caching. Many systems mix them, with REST at the edge and gRPC internally.

### Q: Why is statelessness important in REST?
**Answer:** Statelessness matters because when every request carries everything needed to process it, any server instance can handle any request. That makes horizontal scaling and load balancing simple (no sticky sessions), lets a failed instance be replaced without losing client sessions, makes each request easier to cache, log and debug in isolation, and keeps intermediaries simple. The cost is repeating context, such as an auth token, on every request. Stateless refers to session state on the server; persistent resource state in a database is still expected.

### Q: How do you handle actions such as approve or cancel with REST paths?
**Answer:** Model the action as a change of resource state or as a new sub-resource, rather than putting a verb in the path. One option is to update a state field, for example `PATCH /orders/42` with `{"status": "cancelled"}`, and let the server validate the transition. Another is to create a resource that represents the action, such as `POST /orders/42/approval` or `POST /orders/42/cancellations`, which can also record who acted and why. Many pragmatic APIs accept a controller-style `POST /orders/42/cancel`. Whichever you choose, return `409 Conflict` for invalid state transitions.

### Q: What are the downsides of action-based endpoints?
**Answer:** Action-based endpoints such as `/getUser` or `/approveOrder` multiply without limit, because every new operation needs a new URL, and they lose the shared meaning of HTTP methods. Clients and intermediaries cannot tell from the method whether a call is safe or idempotent, so caches, proxies and retry logic cannot treat it correctly, and a `GET /deleteUser` can even be triggered by a crawler or link prefetcher. They also lead to inconsistent naming across teams, harder-to-navigate documentation, and permissions that are harder to apply per resource and method.

### Q: How do you evolve a non-RESTful API to REST without breaking clients?
**Answer framework:**

1. **Add, don't replace:** build resource-based endpoints alongside the legacy RPC routes, sharing the same business logic.
2. **Route legacy calls to new handlers:** turn old routes into thin adapters, or have a gateway rewrite them, so behaviour stays identical.
3. **Namespace or version the new API:** for example `/v2/orders`, so old and new contracts can coexist.
4. **Deprecate visibly:** document the mapping, send `Deprecation` and `Sunset` headers on old routes, and monitor who still calls them.
5. **Remove only when usage stops:** retire old endpoints after the announced date and after confirming traffic has moved.

### Q: Are HATEOAS and REST required together? Explain.
**Answer:** By Roy Fielding's definition, yes: hypermedia as the engine of application state is one of the uniform interface constraints, and he has said an API that is not hypertext-driven is not REST. In industry practice, no: most APIs called REST stop at Richardson Level 2 and rely on documentation and SDKs instead of links. HATEOAS pays off when clients should discover allowed actions at runtime and the server needs to change URLs or workflows without breaking them. For many internal or simple APIs, teams judge the extra complexity not worth it.

### Q: Give examples of cache-friendly REST patterns.
**Answer:** Cache-friendly REST patterns give each representation a stable URL served by GET and tell caches how long it stays fresh and how to revalidate it. Set `Cache-Control` explicitly, for example `public, max-age=3600` for shared catalogue data, `private` for per-user data and `no-store` for sensitive data. Return `ETag` or `Last-Modified` so clients can revalidate with `If-None-Match` and get a cheap `304 Not Modified`. Serve immutable files from versioned or content-hashed URLs with a long `max-age` plus `immutable`, and send `Vary` when responses differ by a header such as `Accept`.

### Q: Compare PUT vs PATCH in a RESTful design.
**Answer:** PUT replaces the whole resource with the representation in the request, while PATCH applies a partial set of changes. PUT is idempotent by definition, so sending the same body twice leaves the same state, and fields omitted from a PUT body are typically reset or rejected. PATCH is not idempotent in general (an "append item" patch adds an item each time), though a merge patch that sets fields to fixed values usually is. PATCH bodies use formats such as JSON Merge Patch (RFC 7396) or JSON Patch (RFC 6902). Use `If-Match` with either to avoid lost updates.
