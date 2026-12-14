# API Documentation (OpenAPI/Swagger)

Clear documentation accelerates adoption and reduces support burden.

## OpenAPI Basics

- YAML/JSON spec describing endpoints, parameters, schemas
- Tools: Swagger UI, ReDoc, code generators

## Example Skeleton

```yaml
openapi: 3.0.3
info:
  title: Example API
  version: 1.0.0
servers:
  - url: https://api.example.com/v1
paths:
  /users:
    get:
      summary: List users
      parameters:
        - in: query
          name: page
          schema: { type: integer, minimum: 1 }
      responses:
        '200':
          description: OK
          content:
            application/json:
              schema:
                type: object
                properties:
                  data:
                    type: array
                    items: { $ref: '#/components/schemas/User' }
components:
  schemas:
    User:
      type: object
      required: [id, name, email]
      properties:
        id: { type: integer }
        name: { type: string }
        email: { type: string, format: email }
```

## Good Docs Practices

- Examples for requests/responses and errors
- Auth instructions and scopes per endpoint
- Consistent schemas and enums
- Try-it-out consoles and SDKs

## Keeping Docs in Sync

- Contract-first development
- Lint specs (spectral), CI validation
- Generate server stubs and clients

## 🎯 Interview Questions & Answers

### Q: What are the pros and cons of contract-first vs code-first API development?
**Answer:** Contract-first means writing the OpenAPI spec before the code, while code-first generates the spec from annotations or route definitions in the implementation. Contract-first lets consumers review the design early, enables mocks and parallel frontend and backend work, and keeps the spec as the source of truth, but it needs discipline and tooling to make the implementation conform. Code-first is faster to start and the spec can't drift from the routes, but the design tends to follow implementation details, and documentation quality depends on how carefully developers annotate. Either way, validate in CI that the running API matches the spec.

### Q: How do you document pagination, errors and authentication in an API?
**Answer:** Define each one once as a reusable component, reference it from every endpoint, and include concrete examples. For pagination, document the parameters (`limit`, `cursor` or `page`), the maximum page size, the default sort order and the response envelope or `Link` header, including how a client detects the last page. For errors, define one error schema, ideally RFC 9457 Problem Details, list the status codes each operation can return, and keep a catalog of error types with examples. For authentication, declare `securitySchemes` such as OAuth 2.0 or API keys, apply `security` per operation with the required scopes, and explain how to obtain and refresh credentials.

### Q: How do you keep API documentation current?
**Answer:** Make the spec part of every code change and let CI fail when the spec and the implementation disagree. Keep the OpenAPI file in the service's repository, require spec updates in the same pull request, and lint it with a tool such as Spectral. Run contract tests that validate real responses against the spec, and catch breaking changes by diffing the spec against the last release, for example with oasdiff. Generate reference docs, mocks and SDKs from the spec on every release so they can't diverge, and keep hand-written guides short, with examples that are tested.

### Q: How do you version OpenAPI specs?
**Answer:** Keep the spec in source control next to the code, use `info.version` for the document's release version (often semantic versioning), and maintain a separate spec per major API version. Don't confuse `info.version` with the `openapi` field, which states the OpenAPI format version. Backward-compatible changes bump the minor or patch version of the same spec, while breaking changes go into a new major spec served at, say, `/v2`. Tag releases in Git, publish each version's docs at a stable URL, and run a breaking-change diff in CI. Mark operations `deprecated: true` before removing them in the next major version.

### Q: How do you generate SDKs from an OpenAPI spec?
**Answer:** Run a code generator such as OpenAPI Generator against a validated spec to produce typed client libraries, then package and publish them from CI on each spec release. Output quality depends on the spec: give every operation a unique `operationId`, name reusable schemas clearly, document enums and nullability, and describe auth schemes, because these become method names, types and auth helpers. Customize templates or wrap the generated code to add retries, pagination helpers and idiomatic naming instead of hand-editing generated files. Version SDKs with the API, and test them against a mock or staging server before publishing.
