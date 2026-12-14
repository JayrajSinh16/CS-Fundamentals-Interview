# Idempotency

Idempotency means multiple identical requests have the same effect as one request. It’s critical for reliability and retries.

## By HTTP Method

- GET, HEAD, OPTIONS: inherently idempotent
- PUT, DELETE: should be idempotent by design
- POST: not idempotent by default—use idempotency keys when needed

## Idempotency Keys

```http
POST /api/payments
Idempotency-Key: 2f0a6b58-0b97-4f9b-8b19-a1d7a7f8e6d4
Content-Type: application/json

{ "amount": 5000, "currency": "USD", "source": "tok_visa" }

201 Created
Idempotency-Key: 2f0a6b58-0b97-4f9b-8b19-a1d7a7f8e6d4
{
  "id": "pay_123",
  "status": "succeeded"
}

# Same request again
POST /api/payments
Idempotency-Key: 2f0a6b58-0b97-4f9b-8b19-a1d7a7f8e6d4

200 OK
{
  "id": "pay_123",
  "status": "succeeded",
  "idempotent": true
}
```

## Implementing

- Store request hash keyed by Idempotency-Key + endpoint + body
- Return same response for duplicates until expiry window
- Handle concurrency with locks

## When to Use

- Payments, orders, signup, email sending
- Any operation clients might retry

## 🎯 Interview Questions & Answers

### Q: How do you implement idempotency for POST requests?
**Answer:** Have the client generate a unique `Idempotency-Key`, such as a UUID, for each logical operation and send it with the POST; the server stores the key with the outcome of the first request and returns that stored response for any retry with the same key. Scope keys per client and endpoint, save a fingerprint of the request body, and reject a reused key with a different body (the IETF draft uses `422`). Record the key in the same transaction as the side effect, or mark it "in progress" first, so a crash cannot leave the operation done but unrecorded. Expire keys after a bounded window such as 24 hours.

### Q: Why is PUT idempotent while PATCH might not be?
**Answer:** PUT replaces the resource with the complete representation in the request, so sending it once or ten times leaves the same final state; PATCH applies a set of changes, and whether repeating them is safe depends on the change. A JSON Merge Patch that sets `{"status": "shipped"}` gives the same result every time, but an operation like "append an item" or "add 10 to the balance" does not, and RFC 5789 does not require PATCH to be idempotent. To make a PATCH safe to retry, use set-style changes, send it conditionally with `If-Match` and an ETag, or attach an idempotency key.

### Q: How do you handle idempotency-key storage and TTL?
**Answer:** Store each key in a shared, strongly consistent store with its scope, a request fingerprint, a status and the saved response, and expire it after a window longer than any client's retry period, commonly 24 hours. A unique constraint on (client, key) enforces one record per key. Redis with a TTL works for many APIs; for payments, keeping keys in the same database as the business data lets you write the key and the effect in one transaction. Once a key expires, a retry is treated as a new request, so document the window and make clients stop retrying within it.

### Q: What race conditions should you avoid when implementing idempotency?
**Answer:** The main race is two requests with the same key arriving together, both finding no record and both executing the operation. Prevent it by atomically inserting the key with an "in progress" status before doing the work, using a unique constraint or Redis `SET NX`; a concurrent duplicate then gets `409 Conflict` or waits for the first to finish. Also guard against a crash after the operation commits but before the response is saved, which leaves the key stuck "in progress" (use one transaction or a recovery timeout), and against a lock that expires while the first request is still running.

### Q: How does idempotency interact with eventual consistency?
**Answer:** Idempotency is what makes eventual consistency safe, because asynchronous systems retry and deliver messages at least once, so every consumer must tolerate duplicates. In practice each message carries a unique ID, and consumers record processed IDs in an inbox or deduplication table in the same transaction as their side effect, so a redelivered message is skipped. The idempotency store itself must be strongly consistent for each key: if it is replicated asynchronously, a retry routed to a lagging replica may miss the key and run the operation twice. A replayed response may also be older than the resource's current state.
