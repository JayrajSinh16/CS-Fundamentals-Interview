# JSON vs XML

JSON and XML are common data formats for APIs. JSON has become the default for web APIs, while XML still appears in enterprise or legacy systems.

## JSON

- Lightweight, human-readable, native in JavaScript
- Data types: object, array, string, number, boolean, null
- Example:
```json
{
  "id": 123,
  "name": "John",
  "roles": ["user", "admin"],
  "profile": { "bio": "Hello" }
}
```

Pros:
- Smaller payloads
- Easy to parse and use in JS/TS
- Great tooling, schema via JSON Schema

Cons:
- No comments, less verbose metadata
- Limited support for attributes/namespace concepts (compared to XML)

## XML

- Markup language with tags, attributes, and namespaces
- Example:
```xml
<user id="123">
  <name>John</name>
  <roles>
    <role>user</role>
    <role>admin</role>
  </roles>
  <profile>
    <bio>Hello</bio>
  </profile>
</user>
```

Pros:
- Rich metadata, attributes, and validation (XSD)
- Namespaces, transformations (XSLT)

Cons:
- Verbose payloads
- Heavier parsing

## When to Use Which

- JSON: Web/mobile clients, modern APIs, microservices
- XML: Enterprise systems, document-centric data, SOAP services

## Coexistence

- Content negotiation: support both via Accept/Content-Type headers
- Provide schemas: JSON Schema for JSON, XSD for XML

## 🎯 Interview Questions & Answers

### Q: Why is JSON preferred for most web APIs?
**Answer:** JSON maps directly onto the objects, arrays, strings, numbers, booleans and null that most programming languages use, so producing and consuming it takes little code. Browsers parse it natively with `JSON.parse` and `response.json()`, payloads are usually smaller than the equivalent XML because there are no closing tags, and the format has fewer features to secure, with no entities or DTDs. API tooling such as OpenAPI and JSON Schema is built around it. XML's extra features, such as attributes, mixed content and namespaces, are rarely needed for API data.

### Q: How do you validate JSON payloads versus XML payloads?
**Answer:** Validate JSON against a JSON Schema and XML against an XSD (or RELAX NG), after first checking that the payload is well-formed. JSON Schema covers types, required fields, formats, enums, ranges and nested structures, and OpenAPI 3.1 uses it directly; XSD adds element order, attributes, namespaces and a richer type system. For XML, also configure the parser securely by disabling DTDs and external entities, which prevents XXE and entity-expansion attacks. For both formats, enforce size and nesting limits before parsing, and return all validation errors in one response.

### Q: When would you still choose XML today?
**Answer:** Choose XML when an ecosystem, standard or existing contract requires it. Common cases are SOAP services that use WS-Security, enterprise and government integrations, and XML-based standards such as SAML for single sign-on, RSS and Atom feeds, ISO 20022 financial messages, SVG and Office Open XML. XML also suits document-centric data with mixed content, where text and markup interleave, and cases that rely on namespaces, XSD validation or XSLT transformations. For a new general-purpose web API, JSON is usually the better default.

### Q: How do you implement content negotiation to serve both JSON and XML?
**Answer framework:**

1. **Parse `Accept` properly:** use a framework helper or library that honors media ranges and q-values, rather than substring matching.
2. **Choose a representation:** serve the client's highest-ranked supported type, and treat a missing header or `*/*` as JSON.
3. **Serialize from one model:** keep one domain object with a JSON serializer and an XML serializer, so both formats stay in sync.
4. **Label the response:** set `Content-Type: application/json` or `application/xml`, and add `Vary: Accept` so caches store the two formats separately.
5. **Handle mismatches:** return `406 Not Acceptable` with the supported types, or fall back to JSON, when nothing matches; for request bodies, check `Content-Type` and return `415 Unsupported Media Type` for formats you do not accept.

### Q: What are the pros and cons of JSON vs XML in performance and tooling?
**Answer:** JSON usually wins on performance and web tooling, while XML has stronger tooling for schemas, documents and transformations. JSON payloads are typically smaller, and fast parsers are built into browsers and most languages. XML is more verbose, and parsing a large document into a DOM uses a lot of memory, although streaming parsers such as SAX and StAX handle large files well. XML has mature standards for validation (XSD), querying (XPath, XQuery), transformation (XSLT) and signatures; JSON has JSON Schema, OpenAPI and simpler code generation. Compression narrows the size gap, and binary formats such as Protocol Buffers usually beat both when performance matters most.
