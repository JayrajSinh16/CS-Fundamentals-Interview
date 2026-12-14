# Rate Limiting

Rate limiting protects your API from abuse and ensures fair usage across clients.

## Headers

- X-RateLimit-Limit: total allowed in window
- X-RateLimit-Remaining: remaining requests
- X-RateLimit-Reset: UNIX timestamp when window resets
- Retry-After: seconds to wait (for 429 responses)

## Algorithms

- Fixed window
- Sliding window
- Token bucket (leaky bucket)

## Example

```http
GET /api/data
X-API-Key: key_123

200 OK
X-RateLimit-Limit: 1000
X-RateLimit-Remaining: 998
X-RateLimit-Reset: 1693126800

# Exceeded
GET /api/data

429 Too Many Requests
Retry-After: 60
{
  "error": "rate_limit_exceeded",
  "message": "Too many requests"
}
```

## Dimensions

- Per API key/user/IP
- Per endpoint (e.g., login stricter)
- Burst vs sustained

## Distributed Systems

- Use Redis for counters
- Consistent hashing for sharding
- Sync limits across instances

## 🎯 Interview Questions & Answers

### Q: What are the trade-offs between token bucket and sliding window rate limiting?
**Answer:** A token bucket allows controlled bursts while enforcing an average rate, whereas a sliding window enforces a strict count over every rolling interval. A token bucket refills at a fixed rate up to a capacity, so a client can burst up to the capacity and then continue at the refill rate; it needs only a token count and a timestamp per client. A sliding-window log is exact but stores every request timestamp, while a sliding-window counter approximates it cheaply from the current and previous windows. Plain fixed windows are simplest but can let through nearly twice the limit around a window boundary.

### Q: How do you apply rate limits per endpoint and per user?
**Answer:** Apply several limits, each with its own key, and reject the request when any one is exceeded. Typical keys are the user or API key (fair use per customer, often tied to the plan), the IP address (for unauthenticated traffic), the endpoint or route group (stricter limits on expensive or sensitive operations such as search, export and login), and a global limit to protect the backend. A counter key can combine dimensions, for example `user:123:POST /exports`. Check cheap limits first at the gateway, say which limit was hit in the `429` response, and set per-plan limits in configuration rather than code.

### Q: How do you expose rate limit information to clients?
**Answer:** Send the limit, remaining requests and reset time in headers on every response, and return `429 Too Many Requests` with `Retry-After` when the limit is exceeded. Most APIs use the de facto `X-RateLimit-Limit`, `X-RateLimit-Remaining` and `X-RateLimit-Reset` headers; an IETF draft defines standard `RateLimit` and `RateLimit-Policy` headers to replace them. Document whether the reset value is seconds remaining or a Unix timestamp, because APIs differ. Explain which limit was hit in the `429` body, ideally as Problem Details, and list the rate-limit headers in `Access-Control-Expose-Headers` so browser clients can read them.

### Q: How do you protect login endpoints specifically?
**Answer framework:**

1. **Limit on several keys:** count failed attempts per account, per IP and globally, because credential stuffing spreads attempts across many IPs and accounts.
2. **Slow down rather than lock out:** add increasing delays or a CAPTCHA after a few failures; hard lockouts let attackers lock real users out.
3. **Detect credential stuffing:** watch for high failure rates across many accounts, logins with known breached passwords and bot signals.
4. **Use MFA and uniform errors:** MFA makes stolen passwords far less useful, and the same message and similar response time for "unknown user" and "wrong password" prevent account enumeration.
5. **Cover related endpoints:** apply the same protection to password reset, MFA verification and sign-up.

### Q: How do you scale rate limits across multiple servers?
**Answer framework:**

1. **Use a shared counter store:** keep counters in Redis or a similar store and update them atomically, with a Lua script or `INCR` plus expiry, so concurrent servers do not race.
2. **Shard by client key:** partition counters across a Redis cluster so load spreads and each key lives on one node.
3. **Enforce centrally:** apply limits in the API gateway or a dedicated rate-limit service rather than in every application.
4. **Trade accuracy for latency where acceptable:** let each node keep local counters that sync periodically, or give each node a share of the global limit, accepting a small overshoot.
5. **Choose the failure mode:** if the counter store is down, fail open with a local fallback limit, or fail closed for sensitive endpoints such as login.
