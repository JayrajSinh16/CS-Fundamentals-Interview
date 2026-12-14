# REST vs SOAP vs GraphQL

Understanding the differences between REST, SOAP, and GraphQL helps you choose the right API style for your use case. Each has strengths, trade-offs, and ideal scenarios.

## At a Glance

- REST: Resource-oriented, HTTP-based, flexible, widely adopted
- SOAP: Protocol with strict standards, WS-* features, enterprise integration
- GraphQL: Query language with single endpoint, client-driven data fetching

## REST

- Architecture style using HTTP verbs, URIs, status codes
- Resource-based modeling (nouns) and representations (JSON/HTML/XML)
- Stateless, cache-friendly, simple and scalable

Example:
```http
GET /api/v1/users/123
Accept: application/json

200 OK
{
  "id": 123,
  "name": "John",
  "email": "john@example.com"
}
```

Pros:
- Simplicity, HTTP native concepts
- Caching and CDN friendly
- Loose coupling, microservices friendly
- Great tooling and ecosystem

Cons:
- Over/under-fetching possible
- Multiple round-trips for composite views
- Versioning management needed

## SOAP

- Protocol using XML envelopes and strict contracts (WSDL)
- Built-in standards: WS-Security, WS-AtomicTransaction, WS-ReliableMessaging
- Often over HTTP but not limited to it

Example SOAP Request:
```xml
<soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/" xmlns:usr="http://example.com/users">
  <soapenv:Header/>
  <soapenv:Body>
    <usr:GetUserRequest>
      <usr:Id>123</usr:Id>
    </usr:GetUserRequest>
  </soapenv:Body>
</soapenv:Envelope>
```

Pros:
- Strong contracts (WSDL), strict typing
- Advanced enterprise features (security, reliability, transactions)
- Good for legacy/enterprise integrations

Cons:
- Verbose XML, steeper learning curve
- Less suited for browser/mobile clients
- Harder caching, heavier payloads

## GraphQL

- Query language with schema and single endpoint (POST /graphql)
- Clients specify exactly the fields they need
- Strongly typed schema, introspection, powerful tooling

Example:
```http
POST /graphql
Content-Type: application/json

{
  "query": "query($id: ID!) { user(id: $id) { id name posts(limit: 2) { id title } } }",
  "variables": { "id": 123 }
}

200 OK
{
  "data": {
    "user": {
      "id": 123,
      "name": "John",
      "posts": [
        { "id": 1, "title": "Hello" },
        { "id": 2, "title": "World" }
      ]
    }
  }
}
```

Pros:
- Prevents over/under-fetching
- Single endpoint, fewer round-trips
- Strong typing and tooling (GraphiQL, codegen)

Cons:
- Caching more complex (though persisted queries + CDN help)
- N+1 query pitfalls without dataloaders
- Learning curve and server complexity

## When to Choose What

- Choose REST for public APIs, CRUD resources, cache-friendly endpoints
- Choose SOAP for enterprise systems needing WS-* features and strict contracts
- Choose GraphQL for mobile/web clients needing optimized data fetching and complex views

## Interoperability Tips

- REST + GraphQL hybrid: expose GraphQL internally, REST externally
- REST gateway in front of SOAP services for modern clients
- Use BFF (Backend For Frontend) patterns to tailor APIs per client

## 🎯 Interview Questions & Answers

### Q: When would you choose GraphQL over REST?
**Answer:** Choose GraphQL when clients need flexible, nested views of related data and REST would force over-fetching or many round trips. Typical cases are mobile apps on slow networks, frontends with many screen-specific views, and a gateway that combines several backend services into one schema. REST is usually the better fit for simple CRUD, public APIs that rely on HTTP caching and CDNs, file transfers, and teams that do not want to run query-cost limits and resolver tuning. Many systems use both, for example GraphQL as a backend-for-frontend over REST or gRPC services.

### Q: How does caching differ between REST and GraphQL?
**Answer:** REST gets HTTP caching almost for free because each resource has its own URL, so GET responses can be cached by browsers, CDNs and proxies using `Cache-Control` and `ETag`. GraphQL usually sends queries by POST to one `/graphql` endpoint, so standard HTTP caches cannot tell requests apart or store them. GraphQL caching therefore moves elsewhere: normalized client-side caches (such as Apollo Client or Relay) keyed by type and ID, persisted queries sent by GET so a CDN can cache them, and server-side caching of resolver or data-loader results.

### Q: What advantages does SOAP offer in enterprise scenarios?
**Answer:** SOAP offers a strict, machine-readable contract (WSDL with XML Schema) and a set of standardized WS-* extensions that work across vendors. WS-Security provides message-level signing and encryption that stays with the message through intermediaries, whereas TLS protects only a single connection. WS-ReliableMessaging and WS-AtomicTransaction cover guaranteed delivery and distributed transactions, and SOAP can run over transports other than HTTP, such as JMS. Mature tooling generates typed clients from the WSDL, which suits banking, telecom, government and legacy integrations where formal contracts matter more than simplicity.

### Q: How do you prevent N+1 issues in GraphQL?
**Answer:** Prevent N+1 queries by batching and caching data loads within each request, most commonly with the DataLoader pattern. Without it, a query for 100 posts and each post's author runs one query for the posts and 100 more for the authors. A DataLoader collects all author IDs requested in the same tick, fetches them with one `WHERE id IN (...)` query, and caches the results for the rest of the request. Other tools are look-ahead resolvers that join related data based on the requested fields, and query depth or complexity limits that stop clients asking for deeply nested data.

### Q: Compare versioning strategies in REST vs GraphQL.
**Answer:** REST APIs usually version explicitly, in the URL (`/v1/users`), a header, or a media type (`application/vnd.api.v2+json`), and run old and new versions side by side during a migration. GraphQL usually avoids versions and evolves one schema continuously: you add fields and types freely, mark old ones with the `@deprecated` directive, monitor which clients still use them, and remove them once usage stops. This works because GraphQL clients receive only the fields they ask for, so additions never break them. Breaking changes are still possible in both styles and need a deprecation period.

### Q: Can REST be strongly typed like GraphQL? How?
**Answer:** Yes, a REST API can be strongly typed by publishing a machine-readable contract, most commonly an OpenAPI document that uses JSON Schema for every request and response. From that contract you can generate typed clients and server stubs, validate requests at runtime or in a gateway, and run contract tests in CI so the implementation cannot drift. The difference is that GraphQL builds its type system and introspection into the protocol, while REST typing is an add-on you must keep in sync with the code. Other description formats, such as RAML or TypeSpec, serve the same purpose.

### Q: How do you secure SOAP vs REST vs GraphQL endpoints?
**Answer framework:**

1. **Shared basics for all three:** TLS everywhere, authentication (OAuth 2.0 tokens, mTLS or API keys), authorization on every request, input validation, rate limiting and logging.
2. **SOAP:** optionally add message-level security with WS-Security (XML signatures, encryption, SAML or username tokens), and harden XML parsers against XXE and entity-expansion attacks.
3. **REST:** enforce authorization per route and method, and check ownership of every object ID in the path, since broken object level authorization is OWASP API1.
4. **GraphQL:** enforce authorization in resolvers or a field-level layer, because one endpoint exposes the whole schema; add query depth and complexity limits and timeouts, and consider disabling introspection in production or allowing only persisted queries.

### Q: How would you wrap a SOAP service to present a REST API?
**Answer framework:**

1. **Model resources:** map SOAP operations to resources and methods, such as `GetUser` to `GET /users/{id}` and `CreateOrder` to `POST /orders`.
2. **Build an adapter or gateway layer:** generate a SOAP client from the WSDL and translate JSON requests into XML envelopes and responses back into JSON.
3. **Map errors:** convert SOAP faults into proper HTTP status codes and a consistent error body, such as Problem Details (RFC 9457).
4. **Add HTTP features the backend lacks:** caching headers on reads, pagination, and idempotency keys for creates.
5. **Handle cross-cutting concerns:** translate authentication (for example OAuth tokens to WS-Security credentials), and add timeouts and circuit breakers because the legacy service may be slow.

### Q: What are typical performance pitfalls in each style?
**Answer framework:**

1. **REST:** over-fetching large payloads, under-fetching that forces many round trips (chatty APIs), missing pagination, and ignoring cache headers.
2. **SOAP:** large XML envelopes, slow XML parsing and schema validation, and WS-Security signing overhead; responses are rarely HTTP-cacheable because operations go through POST.
3. **GraphQL:** N+1 resolver queries, expensive deeply nested or aliased queries without cost limits, and weak HTTP caching because queries go to one POST endpoint.
4. **Common fixes:** measure first, then add pagination, compression, batching (DataLoader), caching and query-cost limits where the profile shows a problem.

### Q: How do you evolve API schemas and contracts over time?
**Answer:** Evolve contracts through backward-compatible, additive changes by default, and treat removals or renames as breaking changes that need a deprecation process. Adding optional fields, new endpoints or new enum values (if clients tolerate unknown values) is usually safe; removing fields, changing types or making fields required is not. Keep the contract in version control (OpenAPI, GraphQL SDL, WSDL or protobuf), run breaking-change checks in CI, announce deprecations with dates (for example `Deprecation` and `Sunset` headers in REST, `@deprecated` in GraphQL), and track usage before removing anything.
