# API vs Web Service

API and Web Service are related but distinct concepts. Understanding the difference helps in choosing architectures and communicating requirements precisely.

## Definitions

- API (Application Programming Interface)
  - A contract that allows software components to communicate
  - Language-agnostic, protocol-agnostic (can be local in-process, over HTTP, via RPC, etc.)
  - Examples: REST API over HTTP, OS APIs, library SDKs

- Web Service
  - A type of API accessible over a network using web protocols
  - Typically uses HTTP/HTTPS and standardized formats
  - Examples: RESTful web services, SOAP web services

## Key Differences

- Scope: All web services are APIs, but not all APIs are web services
- Transport: APIs can be in-process or over various protocols; web services are over the web (HTTP/etc.)
- Standards: SOAP web services have strict standards; REST web services embrace HTTP semantics
- Formats: APIs may use binary (gRPC/Protobuf), JSON, XML, etc.

## Examples

- API (non-web):
  - Java's Collections API (in-process method calls)
  - OS system call API
  - Database driver API (JDBC)

- Web Service (web API):
  - REST: GET /users/{id}
  - SOAP: POST /UserService with XML envelope
  - GraphQL: POST /graphql with query body

## Comparing Modern Options

- RESTful Web Services
  - Resource-oriented, HTTP methods
  - JSON payloads, status codes, caching

- SOAP Web Services
  - XML envelopes, WSDL contracts
  - WS-* standards, enterprise features

- gRPC (Web API with HTTP/2)
  - Binary Protobuf, strongly typed
  - Streaming, low latency, great for microservices

## Choosing the Right One

- Mobile/web clients: REST or GraphQL
- Inter-service communication: gRPC or REST
- Legacy/enterprise integrations: SOAP
- Browser caching/CDN needs: REST

## 🎯 Interview Questions & Answers

### Q: Is every API a web service? Explain.
**Answer:** No: every web service is an API, but many APIs are not web services. An API is any defined contract that lets software components interact, whether through an in-process library call, an operating-system call or a network protocol. A web service is the subset of APIs exposed over a network using web protocols, usually HTTP, such as REST, SOAP or GraphQL endpoints. For example, Java's Collections API and POSIX file functions are APIs, but neither crosses a network, so neither is a web service.

### Q: Compare REST, SOAP, and gRPC as web services.
**Answer:** REST is a resource-oriented style over HTTP, usually with JSON, and is the easiest to consume from browsers and to cache. SOAP is an XML messaging protocol with a strict WSDL contract and WS-* extensions for security, reliability and transactions, and is found mostly in enterprise and legacy systems. gRPC is an RPC framework over HTTP/2 that uses Protocol Buffers for compact, strongly typed messages, generated clients and bidirectional streaming, which makes it popular between microservices. Browsers need gRPC-Web, usually through a proxy, to call gRPC services, while REST works everywhere.

### Q: When is a non-web API preferable?
**Answer:** A non-web API is preferable when the caller and the code run in the same process or on the same machine, or when the overhead of HTTP is not acceptable. A library call is just a function call, while a network call adds serialization, latency and new failure modes such as timeouts and partial outages. Examples include a math or image-processing library, an OS system call, a database driver, or a device driver interface. When many independent clients or teams need the functionality across a network, a web service becomes the better choice.

### Q: How does network transport affect API design?
**Answer:** Once an API crosses a network, you must design for latency, partial failure and payload size, which barely matter for in-process calls. That pushes you toward coarser-grained operations that do more per call, pagination and compression, timeouts and retries, and idempotent operations so retries are safe. The transport also shapes features: HTTP/1.1 suits request-response and caching, HTTP/2 adds multiplexing and enables gRPC streaming, WebSockets or Server-Sent Events support server push, and message queues allow asynchronous processing. Security matters too, since data in transit needs TLS and every caller must be authenticated.

### Q: How does securing an in-process API differ from securing a web service?
**Answer:** An in-process API is protected mainly by the process and operating-system boundary, while a web service is exposed to the network and must authenticate, authorize and validate every request. For a local library, security is mostly input validation, memory safety and least-privilege permissions for the host process. A web service additionally needs TLS, authentication (OAuth 2.0, mTLS or API keys), object-level authorization on every resource, rate limiting, logging and protection against the OWASP API Security Top 10. SOAP services can also use WS-Security for message-level signing and encryption.

### Q: What trade-offs exist between gRPC and REST?
**Answer:** gRPC trades accessibility for efficiency: it is more compact and strongly typed, while REST is simpler and works almost everywhere. gRPC uses binary Protocol Buffers over HTTP/2, generates clients from `.proto` files, supports bidirectional streaming and deadlines, and fits well between internal microservices. REST uses human-readable JSON that is easy to debug with curl, works natively in browsers, and benefits from HTTP caching and CDNs. gRPC needs gRPC-Web for browsers, is harder to inspect, and some load balancers and proxies need HTTP/2-aware configuration to balance it well.

### Q: Give examples of APIs that are not web services.
**Answer:** APIs that are called in-process or through the operating system, rather than over web protocols, are not web services. Examples include language and library APIs such as Java Collections or the C standard library, operating-system APIs such as POSIX system calls (`open`, `read`, `fork`) or Win32, database driver APIs such as JDBC and ODBC, graphics APIs such as OpenGL or Vulkan, and browser APIs such as the DOM or `localStorage`. Each is a contract between software components, but none is reached by a remote client over HTTP.

### Q: How do you expose a non-web API as a web service?
**Answer framework:**

1. **Wrap it in a service:** write a thin HTTP (or gRPC) server that calls the library or system API internally.
2. **Design the remote contract:** model coarse-grained resources or operations instead of mirroring every fine-grained function, and describe them in OpenAPI or protobuf.
3. **Translate data and errors:** map in-memory types to JSON or Protobuf, and map exceptions to HTTP status codes with a consistent error body.
4. **Add network concerns:** TLS, authentication, authorization, input validation, timeouts and rate limiting.
5. **Handle slow or stateful work:** return `202 Accepted` with a job resource for long operations, and keep the service stateless so it can scale.

### Q: What does protocol-agnostic API design mean?
**Answer:** Protocol-agnostic API design means defining the API's operations and data model independently of any one transport, so the same contract can be exposed over HTTP/REST, gRPC, a message queue or an in-process call. In practice you keep business logic in a core layer with transport-neutral inputs and errors, and add thin adapters per protocol, an approach often called hexagonal or ports-and-adapters architecture. Some tools support this directly, for example gRPC services also exposed as JSON over HTTP through transcoding. The trade-off is that a lowest-common-denominator contract may not use each protocol's strengths, such as HTTP caching.

### Q: How would you migrate SOAP services to REST?
**Answer framework:**

1. **Inventory and model:** list SOAP operations and their consumers, then map them to resources and HTTP methods, such as `GetOrder` to `GET /orders/{id}`.
2. **Put a facade first:** expose the new REST API through a gateway or adapter that still calls the SOAP backend, so clients can switch before the backend changes.
3. **Migrate incrementally (strangler fig):** reimplement endpoints natively behind the same REST contract one at a time, shifting traffic gradually.
4. **Replace WS-* features deliberately:** WS-Security with OAuth 2.0 and TLS or mTLS, WS-ReliableMessaging with idempotency keys and retries, and distributed transactions with sagas or compensating actions.
5. **Run both in parallel, then retire:** compare outputs, monitor remaining SOAP traffic, announce a sunset date, and switch the old endpoints off when traffic stops.
