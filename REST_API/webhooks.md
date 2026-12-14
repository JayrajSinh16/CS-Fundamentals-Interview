# Webhooks

Webhooks let your API notify clients of events via HTTP callbacks.

## Design

- Event types: user.created, order.paid, invoice.failed
- Subscriptions: register callback URL and events
- Retries with exponential backoff
- Signature verification (HMAC)

## Delivery Example

```http
POST https://client.example.com/webhooks
Content-Type: application/json
X-Signature: t=1693126800,v1=hex(hmac_sha256(secret, payload))
X-Event-Type: order.paid

{
  "id": "evt_123",
  "type": "order.paid",
  "data": { "order_id": "ord_999", "amount": 5000 }
}

# Client responds
200 OK
```

## Retry

- 2xx = success
- Non-2xx: retry with backoff; stop after N attempts
- Idempotency key for webhook deliveries

## Security

- Verify signatures and timestamps
- Rotate secrets
- Use allow-listed IPs or mTLS for high-security

## Management

- Dashboard to view deliveries, replays
- Dead letter queue for repeated failures

## 🎯 Interview Questions & Answers

### Q: How do you ensure webhook reliability and idempotency?
**Answer framework:**

1. **Persist before sending:** write each event to a durable outbox or queue in the same transaction as the business change, so an event isn't lost if the sender crashes.
2. **Retry with backoff:** treat only `2xx` as success, retry other responses and timeouts with exponential backoff and jitter, and move events to a dead-letter queue after the last attempt.
3. **Assume at-least-once delivery:** give every event a unique ID (such as `evt_123`) that stays the same across retries.
4. **Deduplicate on the receiver:** the consumer records processed event IDs and skips repeats, ideally in the same transaction as its side effects.
5. **Acknowledge fast:** the receiver returns `2xx` quickly and processes the event asynchronously, so slow work doesn't cause timeouts and duplicate retries.
6. **Don't rely on ordering:** include timestamps or resource versions so consumers can ignore out-of-date events.

### Q: How do you secure webhooks?
**Answer:** Sign every delivery and have receivers verify the signature, typically an HMAC-SHA256 over a timestamp and the raw body using a per-endpoint secret, compared in constant time. Include the timestamp in the signed content and reject deliveries older than a few minutes to block replays, and deduplicate by event ID. Deliver only to HTTPS URLs, validate subscriber URLs against SSRF by blocking private and cloud-metadata addresses (also after redirects), and support secret rotation with two valid secrets during the overlap. Keep payloads minimal so receivers fetch sensitive details through the authenticated API, and add mTLS or IP allow-lists for high-security integrations.

### Q: How do you handle webhook receiver downtime gracefully?
**Answer:** Keep retrying with exponential backoff and jitter over a long window, often hours to a few days, then park undelivered events in a dead-letter queue instead of dropping them. Track each endpoint's health: after repeated failures, stop or slow deliveries to it (a circuit breaker), notify the owner, and eventually disable the subscription. Honor `Retry-After` when the receiver answers `429` or `503`, and use per-endpoint queues so one slow client can't delay the others. When the client recovers, let it replay missed events from a dashboard or API, or fetch them from an events endpoint such as `GET /events?since=...`.

### Q: What admin tools help troubleshoot webhooks?
**Answer:** The most useful tools are a searchable delivery log, manual replay, a test-event sender and per-endpoint health dashboards. For each attempt, the log should show the event ID and type, target URL, request headers and body, response status and body excerpt, latency and next retry time. Replay should work for single events and for a time range, and operators need a view of the dead-letter queue. Dashboards with success rate, latency and consecutive failures, plus alerts when an endpoint starts failing, catch problems early. Self-service settings for secrets, event filters and enabling or disabling endpoints help subscribers fix issues themselves.

### Q: Compare polling vs webhooks vs SSE.
**Answer:** With polling the client asks repeatedly, with webhooks the server calls the client's HTTP endpoint when an event happens, and with SSE the server streams events over one long-lived HTTP connection. Polling is the simplest and works anywhere, but it adds latency up to the poll interval and wastes requests when nothing changes. Webhooks suit server-to-server integrations: they are near real-time and efficient, but the receiver needs a public endpoint and must handle signatures, retries and duplicates. SSE suits browsers and dashboards that need live one-way updates and reconnects automatically, but each client holds an open connection. Many APIs pair webhooks with a polling endpoint for reconciliation.
