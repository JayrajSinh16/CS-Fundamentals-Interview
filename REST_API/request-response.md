# HTTP Request/Response Structure

Understand the on-the-wire structure before diving into payload specifics.

## Request
- Start line: METHOD SP REQUEST-TARGET SP HTTP-VERSION (e.g., `GET /orders/123 HTTP/1.1`)
- Headers: key-value pairs describing metadata (Host, Accept, Authorization, etc.)
- Empty line
- Body: optional (POST/PUT/PATCH usually include JSON/XML/form-data)

Example:
```http
POST /orders HTTP/1.1
Host: api.example.com
Content-Type: application/json
Accept: application/json
Authorization: Bearer <token>

{ "items": [{"sku":"A1","qty":2}] }
```

## Response
- Status line: HTTP-VERSION SP STATUS-CODE SP REASON-PHRASE (e.g., `HTTP/1.1 201 Created`)
- Headers: metadata (Content-Type, Cache-Control, ETag, Location)
- Empty line
- Body: optional (JSON for success/error per your API guidelines)

Example:
```http
HTTP/1.1 201 Created
Content-Type: application/json
Location: /orders/123
ETag: "v1-abc123"

{ "id": 123, "status": "pending" }
```

## 🎯 Interview Questions & Answers

### Q: What are the parts of an HTTP request and an HTTP response?
**Answer:** Both have a start line, header fields, an empty line and an optional body. A request's start line holds the method, the request target and the protocol version (`POST /orders HTTP/1.1`); a response's status line holds the version, a three-digit status code and a reason phrase (`HTTP/1.1 201 Created`). Headers carry metadata such as `Content-Type`, `Authorization` or `Location`, and the body carries the representation, such as a JSON document. The empty line marks where the headers end.

### Q: How does the receiver know where an HTTP/1.1 message body ends?
**Answer:** It uses `Content-Length` when the size is known in advance, or `Transfer-Encoding: chunked` when the sender streams the body in size-prefixed chunks that end with a zero-length chunk. Responses that never have a body, such as `204`, `304` and any response to `HEAD`, end after the headers. As a last resort, a response can be ended by closing the connection, which prevents reusing it. A message with both headers, or with conflicting `Content-Length` values, is a classic source of request smuggling, so RFC 9112 makes `Transfer-Encoding` take precedence and lets servers reject such requests.

### Q: Which headers does an HTTP/1.1 request need?
**Answer:** Only `Host` is mandatory: a server must answer `400 Bad Request` to an HTTP/1.1 request that has no `Host` header or more than one. The rest depends on the request. A request with a body should send `Content-Type` plus `Content-Length` or `Transfer-Encoding`, clients usually send `Accept` to say which formats they want, and protected APIs need `Authorization`. In HTTP/2 and HTTP/3 the `:authority` pseudo-header plays the role of `Host`.

### Q: How do HTTP/2 and HTTP/3 change the request and response structure?
**Answer:** They keep HTTP's semantics (methods, status codes, headers and bodies) but replace the text format with binary frames. The start line becomes pseudo-headers: `:method`, `:scheme`, `:authority` and `:path` for requests, and `:status` for responses, with no reason phrase. Headers travel compressed in `HEADERS` frames (HPACK in HTTP/2, QPACK in HTTP/3) and the body in `DATA` frames, and many requests share one connection as separate streams. Header names must be lowercase, and connection-specific headers such as `Connection` and `Transfer-Encoding` are not allowed.

### Q: Can a GET request have a body?
**Answer:** It can be sent, but you shouldn't rely on it: RFC 9110 says content in a GET request has no generally defined meaning, and servers, proxies and caches may ignore it or reject the request. Caches key on the URL, so two GETs that differ only in their body can receive the same cached response. Put parameters in the query string, or for large or complex queries use `POST` to a search resource, or the proposed `QUERY` method where it is supported.

For body design patterns and conventions, see: [Request/Response Body Structure](./request-response-body.md).
