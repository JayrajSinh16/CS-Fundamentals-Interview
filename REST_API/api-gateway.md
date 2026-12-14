# API Gateway

An API Gateway is a reverse proxy that routes, secures, and manages API traffic for microservices.

## Responsibilities

- Routing and load balancing
- Authentication and authorization
- Rate limiting and quotas
- Caching and compression
- Request/response transformation
- Observability: logging, tracing, metrics

## Patterns

- Edge gateway for external clients
- Internal gateway for service-to-service
- BFF (Backend for Frontend) per client type

## Example Policy (pseudo-YAML)

```yaml
routes:
  - path: /api/users/**
    upstream: http://users-svc:8080
    auth: oauth2
    rate_limit: 1000/hour
    cache:
      enabled: true
      ttl: 60s
    transform:
      request:
        headers:
          add:
            X-Request-Id: ${uuid}
      response:
        remove_headers: ["Server", "X-Powered-By"]
```

## Gateway vs Service Mesh

- Gateway: north-south traffic
- Mesh: east-west traffic between services (sidecars)
- Often used together

## 🎯 Interview Questions & Answers

### Q: Why use an API gateway in a microservices architecture?
**Answer:** A gateway gives clients one stable entry point and handles cross-cutting concerns in one place instead of in every service. It routes requests to the right service, terminates TLS, authenticates callers, enforces rate limits and quotas, and adds logging, tracing and metrics. It also hides the internal service layout, so you can split, merge or move services without breaking client URLs, and it can aggregate calls or shape responses per client type (the BFF pattern). The cost is an extra network hop and a critical component that must be highly available, and it should not absorb business logic.

### Q: How do you split authentication and authorization between the gateway and the services?
**Answer:** The gateway typically handles authentication and coarse checks, while each service enforces fine-grained authorization on its own data. At the edge, the gateway validates the token (signature, expiry, issuer, audience) or introspects it, rejects bad requests with `401`, and can check broad scopes or roles. Services then decide whether this caller may act on this specific resource, for example whether user 42 owns order 99, because only they know the data; skipping that step causes broken object-level authorization (BOLA). Forward identity as the validated JWT or a signed internal token rather than a plain `X-User-Id` header that any internal caller could forge.

### Q: Should rate limiting live in the gateway or in the services?
**Answer:** Usually both, with different goals. The gateway enforces per-client limits and quotas, by API key, user, IP or plan, and sheds abusive traffic before it reaches backends, returning `429 Too Many Requests` with `Retry-After`. Gateways running as many instances need shared counters, for example in Redis, or approximate per-node limits. Services add limits that only they can judge, such as protecting an expensive endpoint, a database or a downstream dependency through concurrency limits, bulkheads or load shedding. A practical rule is to put business and tenant quotas at the edge and capacity protection next to the resource it protects.

### Q: How do you run canary releases through an API gateway?
**Answer framework:**

1. **Deploy side by side:** run the new version next to the stable one as a separate upstream.
2. **Split traffic by weight:** route a small share, for example 1–5%, to the canary, or start with internal users or requests carrying a header such as `X-Canary: true`.
3. **Keep users sticky:** hash on user or session ID so one user doesn't switch between versions mid-session.
4. **Compare metrics:** watch error rate, latency percentiles and business KPIs for the canary against the baseline, ideally with automated analysis.
5. **Promote or roll back:** raise the weight in steps, or route all traffic back to stable at once if metrics degrade; both versions must stay compatible with shared data and contracts during the rollout.

### Q: Compare API gateway and service mesh features.
**Answer:** An API gateway manages north-south traffic entering the system from external clients, while a service mesh manages east-west traffic between services. Gateways focus on API product concerns: external authentication, API keys, quotas and rate limits, request transformation, versioning and developer portals. A mesh such as Istio or Linkerd uses sidecar or per-node proxies to give every service-to-service call mTLS, retries, timeouts, circuit breaking, traffic splitting and uniform telemetry without code changes. They overlap on routing, traffic splitting and observability, and are often used together, with the gateway at the edge and the mesh inside.
