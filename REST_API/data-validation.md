# Data Validation

Robust validation ensures data quality and prevents security issues. Validate all inputs at the edge and return helpful errors.

## What to Validate

- Types: string, number, boolean, array, object
- Required fields and optional fields with defaults
- Ranges and lengths (min/max)
- Formats: email, UUID, ISO dates, URLs
- Enums and allowed values
- Nested objects and arrays

## Examples

```http
POST /api/products
Content-Type: application/json

{
  "name": "Laptop",
  "price": 1299.99,
  "currency": "USD",
  "category": "electronics",
  "tags": ["work", "portable"],
  "specs": {
    "cpu": "i7",
    "ram_gb": 16,
    "storage_gb": 512
  }
}

201 Created
{
  "id": 1001,
  "name": "Laptop",
  "price": 1299.99,
  "currency": "USD",
  "category": "electronics",
  "tags": ["work", "portable"],
  "specs": { "cpu": "i7", "ram_gb": 16, "storage_gb": 512 }
}
```

Invalid example:
```http
POST /api/products
{
  "name": "",
  "price": -5,
  "currency": "USDX",
  "specs": { "ram_gb": "sixteen" }
}

400 Bad Request
{
  "error": "validation_failed",
  "details": [
    { "field": "name", "code": "required" },
    { "field": "price", "code": "min_value", "min": 0 },
    { "field": "currency", "code": "enum", "allowed": ["USD","EUR","INR"] },
    { "field": "specs.ram_gb", "code": "type_number" }
  ]
}
```

## JSON Schema (example)

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://example.com/schemas/product.schema.json",
  "type": "object",
  "required": ["name", "price", "currency"],
  "properties": {
    "name": { "type": "string", "minLength": 1 },
    "price": { "type": "number", "minimum": 0 },
    "currency": { "type": "string", "enum": ["USD", "EUR", "INR"] },
    "category": { "type": "string" },
    "tags": { "type": "array", "items": { "type": "string" }, "maxItems": 10 },
    "specs": {
      "type": "object",
      "properties": {
        "cpu": { "type": "string" },
        "ram_gb": { "type": "integer", "minimum": 1 },
        "storage_gb": { "type": "integer", "minimum": 16 }
      },
      "additionalProperties": false
    }
  },
  "additionalProperties": false
}
```

## Best Practices

- Validate at the edge (controller/middleware)
- Use schemas for consistency and docs
- Return all validation errors together
- Prevent SQLi/XSS with parameterized queries and output encoding, not input sanitizing alone
- Enforce limits (payload size, array length)

## 🎯 Interview Questions & Answers

### Q: How do you structure validation errors for a good user experience?
**Answer:** Return all validation errors at once, in a consistent structure with one entry per problem that a client can map to the matching form field. Each entry should carry the field path (`specs.ram_gb`, `items[2].quantity`), a stable error code (`required`, `min_value`, `enum`), constraint details such as `min` or `allowed`, and a human-readable message. Use `400 Bad Request`, or `422 Unprocessable Content` if you separate well-formed but invalid input from malformed input, and consider Problem Details (RFC 9457) as the envelope. Clients can turn codes into localized messages, and responses should never echo sensitive input such as passwords.

### Q: What are the trade-offs between JSON Schema and custom validators?
**Answer:** JSON Schema is declarative, language-neutral and reusable, while custom validators can express logic that a schema cannot. One schema can drive the OpenAPI docs, client-side checks, code generation and server validation, and it handles types, required fields, formats, ranges, enums and nesting well. It is weak at comparing fields ("end date after start date"), at checks that need the database ("email not already registered") and at tailored error messages. Custom code handles those easily, but it must be documented and kept in sync by hand. A common approach is JSON Schema for structure plus custom code for business rules.

### Q: Where should validation live in a layered architecture?
**Answer:** Validation belongs in several layers, each checking what it owns. At the API edge, in middleware or controllers, check syntax and shape: types, required fields, formats, ranges and size limits, and reject bad input before doing any work. In the domain or service layer, enforce business rules and invariants, such as stock availability or allowed state transitions, so they hold whichever entry point calls the code. In the database, keep `NOT NULL`, unique and foreign-key constraints as the last line of defense against races and bugs. Client-side validation only improves user experience; it is never a security control.

### Q: How do you validate nested arrays and objects?
**Answer:** Validate nested data recursively against a schema that defines every level, and report each error with its full path. In JSON Schema, describe each nested object with `properties`, `required` and `additionalProperties: false`, and each array with `items`, `minItems`, `maxItems` and, where needed, `uniqueItems`. Errors should point at the exact element, such as `items[3].quantity` or the JSON Pointer `/items/3/quantity`. Also cap array lengths, nesting depth and total payload size, because deeply nested or very large payloads can exhaust CPU and memory before validation finishes.

### Q: How do you keep validation and OpenAPI specs in sync?
**Answer:** Make one artifact the single source of truth and generate or enforce everything else from it. With a spec-first approach, you write the OpenAPI document, validate requests at runtime with middleware that reads it, and generate server stubs and client types from it. With a code-first approach, you declare schemas in code, for example with Pydantic, Zod or Bean Validation annotations, and generate the OpenAPI document from them, as FastAPI does. Either way, add CI checks: lint the spec, run contract tests that compare real responses with it, and flag breaking changes with a spec diff tool.
