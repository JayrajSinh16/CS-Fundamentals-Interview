# REST in Microservices

REST is commonly used for communication between microservices and between clients and the system.

## Internal vs External APIs

- External (north-south): stable, versioned, consumer-friendly
- Internal (east-west): optimized, smaller contracts, may use gRPC

## Patterns

- API Gateway at the edge
- Service decomposition by bounded contexts
- Synchronous REST with retries + circuit breaker
- Async messaging for events (outbox, saga)

## Resilience

- Timeouts, retries with backoff, jitter
- Circuit breaker and bulkheads
- Idempotency and deduplication

## Data Ownership

- Each service owns its data
- Avoid distributed transactions; use eventual consistency
- Patterns: Saga, CQRS, event sourcing

## Observability

- Correlation IDs across services
- Distributed tracing (W3C Trace Context)
- Centralized logging + metrics

## 🎯 Interview Questions & Answers

### Q: When should microservices communicate synchronously vs asynchronously, and why?
**Answer:** Use synchronous calls (REST or gRPC) when the caller needs an answer to continue, such as fetching data to build a response; use asynchronous messaging when the work can happen later or several services need to react to the same event. Synchronous calls are simpler to reason about and debug, but they couple availability and latency: if the callee is slow or down, so is the caller. Asynchronous events through Kafka, RabbitMQ or SQS decouple services in time, absorb load spikes and allow fan-out, at the cost of eventual consistency, duplicate handling and harder tracing. Many systems use sync for queries and async for propagating state changes.

### Q: How do you avoid tight coupling between microservices?
**Answer:** Give each service one bounded context with its own data, and let other services reach that data only through its API or published events, never through a shared database. Keep contracts small and stable, evolve them additively, and make consumers tolerant readers that ignore unknown fields. Prefer events for propagating state changes, so producers don't need to know their consumers, and avoid long synchronous call chains in which one slow service blocks many others. Limit shared libraries to infrastructure concerns rather than domain models. A warning sign of coupling is a feature that needs coordinated deploys of several services.

### Q: How do you implement the saga pattern with REST endpoints?
**Answer framework:**

1. **Split the transaction:** break the business operation into local transactions, one per service, each exposed as an endpoint such as `POST /payments` or `POST /reservations`.
2. **Define compensations:** give each step an undo action, such as `POST /payments/{id}/refund` or `DELETE /reservations/{id}`, because committed work in another service can't be rolled back.
3. **Choose the coordination style:** an orchestrator calls each step and tracks saga state, or services react to each other's events (choreography); orchestration is usually easier to follow with REST.
4. **Make every call idempotent:** send an `Idempotency-Key` or saga ID so retries after timeouts don't charge or book twice.
5. **Persist and expose progress:** store saga state durably so it resumes after crashes, and expose it as a resource, often answering the client with `202 Accepted` and a status such as `pending` on `GET /orders/{id}`.

### Q: How do you handle partial failures across services?
**Answer:** Assume any remote call can fail or hang, and design each caller to contain the failure instead of spreading it. Set timeouts on every call, retry only idempotent or idempotency-keyed operations with exponential backoff and jitter, and use circuit breakers to stop calling a failing dependency. Bulkheads, such as separate connection or thread pools, keep one slow dependency from exhausting shared resources. Then degrade gracefully: serve cached or default data, hide optional features, or accept the request and finish it asynchronously. For multi-step writes, use sagas with compensations and the outbox pattern instead of distributed transactions.

### Q: How do versioning and compatibility strategies differ for internal and external APIs?
**Answer:** External APIs need explicit, long-lived versions because you don't control the clients, while internal APIs usually evolve one version continuously and rely on backward compatibility plus coordinated migration. Externally, version in the URL or a header (`/v1/`, `/v2/`), make only additive changes within a version, announce deprecations with `Deprecation` and `Sunset` headers, and support old versions for a published period. Internally, add fields but don't remove or repurpose them until all consumers have moved, and verify compatibility with consumer-driven contract tests such as Pact in CI. For gRPC or events, schema registries with Protobuf or Avro compatibility checks serve the same purpose.
