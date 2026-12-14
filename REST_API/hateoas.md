# HATEOAS (Hypermedia as the Engine of Application State)

HATEOAS enriches responses with links that tell clients what they can do next, reducing hardcoded client logic and improving discoverability. It is the hypermedia part of REST's uniform interface constraint, and level 3 of the Richardson Maturity Model.

## Why it matters
- Decouples clients from URL structures
- Encourages workflow guidance via link relations (rel)
- Enables evolvable APIs without breaking clients

## Minimal example
```json
{
  "id": 123,
  "status": "pending",
  "_links": {
    "self": { "href": "/orders/123" },
    "customer": { "href": "/customers/42" },
    "cancel": { "href": "/orders/123/cancel", "method": "POST" },
    "pay": { "href": "/orders/123/payment", "method": "POST" }
  }
}
```
- `cancel` and `pay` appear because the order is `pending`. Links reflect the actions valid in the current state, so a shipped order would not offer `cancel`.
- `_links` follows the HAL convention. HAL itself has no `method` field, so method hints like these are a custom extension; formats such as Siren model actions with explicit methods.

## Design tips
- Include stable rel names (self, next, prev, cancel, pay) and document them
- Provide method hints and, optionally, content types
- Keep links minimal; avoid spamming every related resource
- Links can also travel in the HTTP `Link` header (RFC 8288), which is common for pagination: `Link: <https://api.example.com/orders?page=3>; rel="next"`

## Trade-offs
- Extra payload size and implementation effort
- No single standard format: HAL, JSON:API, Siren and others compete
- Many public APIs rely on docs over hypermedia; HATEOAS shines for complex workflows and internal clients

## 🎯 Interview Questions & Answers

### Q: What problems does HATEOAS solve, and when is it overkill?
**Answer:** It stops clients from hard-coding URLs and business rules. The server tells them which actions are valid right now, so URLs and workflows can change without breaking clients. It is overkill for simple CRUD APIs, or when clients are tightly coupled to a known backend and are coded against documentation anyway, which describes most public APIs.

### Q: How do you version and document link relations?
**Answer:** Use registered relation names where they exist (`self`, `next`, `prev`, `edit`, from the IANA link relations registry). Document custom relations, ideally as URIs or CURIEs that point to their documentation. Treat relation names as part of the contract: add new ones freely, but never rename or repurpose existing ones without a new version.

### Q: Compare HATEOAS with out-of-band API documentation.
**Answer:** With out-of-band documentation, clients build URLs and decide which actions are allowed from the docs, so server-side changes can break them. With HATEOAS, the response itself carries the available transitions, and the docs mainly describe relation names and media types. In practice most APIs combine the two: an OpenAPI spec for the shapes, plus a few links such as `self` and pagination.

### Q: How would you test presence and correctness of hypermedia links?
**Answer:** Assert in API tests that the expected relations are present or absent for each resource state; for example, `cancel` exists while an order is `pending` and disappears once it is `shipped`. Follow each link and check that it returns the expected status and media type. Validate the response against the schema of the hypermedia format (HAL, JSON:API) in contract tests.
