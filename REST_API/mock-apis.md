# Mock APIs

Mock APIs simulate endpoints for development, testing, and onboarding.

## Benefits

- Parallel development (frontend/backend)
- Consistent, predictable responses
- Test edge cases and error conditions

## Approaches

- Static mocks (JSON files, mock servers)
- Contract-driven mocks (OpenAPI + Prism/MSW/Pact)
- Dynamic mocks with scripts (Node/Express, WireMock)

## Example (Prism)

```bash
prism mock openapi.yaml
```

## Example (Express)

```js
const express = require('express');
const app = express();
app.get('/api/users/:id', (req, res) => {
  res.json({ id: req.params.id, name: 'Mock User' });
});
app.listen(3001);
```

## Best Practices

- Base mocks on OpenAPI schemas
- Support scenario switching (happy path, errors)
- Record/replay for integration testing

## 🎯 Interview Questions & Answers

### Q: How do you keep mocks in sync with API contracts?
**Answer:** Generate mocks from the contract instead of writing them by hand, and verify the contract against the real provider. Tools such as Prism serve responses straight from the OpenAPI spec, so a spec change updates the mock automatically. For hand-written or recorded mocks, validate their responses against the spec schemas in CI. Consumer-driven contract testing with Pact closes the loop: consumer tests produce a contract, and the provider's CI checks that the real API still satisfies it. Treat mock drift as a failing test, not a documentation problem.

### Q: When should you use static vs dynamic mocks?
**Answer:** Use static mocks, such as fixed JSON files or spec examples, for fast, deterministic fixtures in UI work, demos and simple tests. Use dynamic mocks when the response must depend on the request or on state: echoing input, different results per ID, a create-then-read flow, pagination, errors triggered by specific inputs, or delays. Static mocks are easy to write and review but become unwieldy as scenarios multiply. Dynamic mocks (WireMock templates, an Express server, Prism's dynamic mode) cover more cases, but their logic can itself be wrong or drift from the real API. Start static and add dynamic behavior only where tests need it.

### Q: How do you simulate rate limiting, delays and errors with mocks?
**Answer:** Configure the mock to return those conditions on demand, triggered by a scenario switch, a special header or a request count. For rate limiting, return `429 Too Many Requests` with `Retry-After` after N requests, so you can test client backoff. For delays, add fixed or random latency, for example WireMock's `fixedDelayMilliseconds`, including delays longer than the client's timeout. For errors, return `500` and `503`, validation errors in the real error format, malformed JSON and dropped connections. Prism, for example, lets a test pick a documented response with the `Prefer: code=429` request header.

### Q: How do mocks help with CI/CD pipelines?
**Answer:** Mocks let CI run integration-style tests without real downstream services that may be slow, flaky, costly or unreachable from the build environment. Tests become fast and deterministic, failures point at your code rather than a third party's outage, and you can cover error paths such as timeouts, `5xx` and `429` that are hard to trigger for real. Mocks generated from the OpenAPI spec also let frontend and consumer pipelines run before the backend is deployed. The trade-off is that mocks can drift from reality, so pair them with contract tests and a smaller set of tests against staging or real services.

### Q: How do you transition from mocks to real services?
**Answer framework:**

1. **Make the base URL configurable:** clients read the API location from environment config, so switching from mock to real service is a configuration change, not a code change.
2. **Verify the contract first:** run contract tests (Pact or spec validation) against the real implementation before switching consumers over.
3. **Switch gradually:** move one endpoint or environment at a time, starting with development and staging, and keep a feature flag to fall back to the mock.
4. **Test real conditions:** real authentication, latency, pagination and error responses often expose assumptions the mocks hid.
5. **Keep the mocks:** retain them, generated from the same spec, for unit tests, CI and failure scenarios.
