# API Monitoring

Monitoring ensures API reliability, performance, and business SLAs.

## What to Monitor

- Availability and uptime (SLA/SLO)
- Latency percentiles (p50/p95/p99)
- Error rates by code/class
- Throughput (RPS), saturation, resource usage
- Business KPIs (orders, signups)

## Techniques

- Health checks (/health, /ready, /live)
- Synthetic checks from multiple regions
- Distributed tracing (W3C Trace Context)
- Structured logs with correlation IDs
- Metrics and dashboards (Prometheus, Grafana)

## Alerting

- Define SLOs and error budgets
- Multi-signal alerts (error rate + latency)
- On-call runbooks and playbooks

## Example Health Endpoint

```http
GET /health
200 OK
{
  "status": "healthy",
  "dependencies": {
    "db": { "status": "ok", "latency_ms": 5 },
    "redis": { "status": "ok", "latency_ms": 1 }
  }
}
```

## 🎯 Interview Questions & Answers

### Q: What are the key SLOs for an API?
**Answer:** The core API SLOs are usually availability, measured as the share of valid requests that succeed without a `5xx`, and latency, measured as the share of requests served under a threshold. An example pair might be "99.9% of requests succeed over 30 days" and "99% of `GET /orders` calls finish in under 300 ms". Define them per critical endpoint or user journey, measure as close to the client as possible, and usually exclude client errors (`4xx`) from failures. Some APIs add freshness, correctness or throughput SLOs. Each SLO yields an error budget that guides alerting and release decisions.

### Q: How do you trace requests across services?
**Answer:** Use distributed tracing: assign each request a trace ID at the edge and propagate it, with the current span ID, on every downstream call, so a tracing backend can rebuild the full request tree. The W3C Trace Context standard defines the `traceparent` and `tracestate` headers for this, and OpenTelemetry SDKs create spans and propagate context automatically for common HTTP frameworks, clients and message queues. Each service exports spans with timing, status and attributes to a backend such as Jaeger or Grafana Tempo, and writes the trace ID into its logs so logs and traces can be joined. Sample to control cost, keeping errors and slow requests.

### Q: How do you detect partial outages?
**Answer:** Break metrics down by dimension, because a partial outage can look healthy in global averages. Track error rate and latency per endpoint, region, availability zone, instance, tenant, client version and dependency, and alert when one slice deviates even if the total stays within SLO. Run synthetic checks from several regions against critical user journeys, not just `/health`, and use readiness checks that cover key dependencies so load balancers remove broken instances. Watch business signals too: a sudden drop in orders or logins from one region can reveal failures that return `200` with wrong data or never reach your servers.

### Q: What metrics predict API incidents early?
**Answer:** Saturation and trend signals usually move before errors do. Watch queue depth and consumer lag, connection-pool and thread-pool usage, CPU throttling, memory growth, disk usage and database replication lag. Rising p99 latency often comes before failures, as do growing retries and timeouts to dependencies, circuit breakers opening and an increasing rate of `429` responses. Error-budget burn rate is a strong early warning, because a fast burn shows the SLO will be missed if nothing changes. Also track certificate expiry, quota usage and recent deploys or config changes, since many incidents follow a change.

### Q: How do you design actionable alerts?
**Answer:** Alert on user-facing symptoms tied to SLOs, and page a person only when someone must act now. Prefer multi-window, multi-burn-rate alerts on the error budget, for example a fast burn over one hour and a slower burn over six hours, to static thresholds on CPU or single errors. Every alert should say what is broken and the impact, and link to a dashboard and a runbook with first steps. Send low-urgency issues to a ticket queue instead of paging, group related alerts to avoid floods, and regularly delete or tune alerts that fire without leading to action.
