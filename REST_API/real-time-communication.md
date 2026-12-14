# Long Polling vs WebSockets vs Server-Sent Events (SSE)

Real-time communication patterns for delivering updates to clients.

## Long Polling

- Client requests and server holds connection until data or timeout
- Simple to implement, works everywhere
- Higher overhead; not true real-time under load

Example:
```http
GET /api/updates?cursor=abcd

200 OK
{
  "events": [ ... ],
  "next_cursor": "efgh"
}
```

## WebSockets

- Full-duplex, persistent connection over TCP (ws/wss)
- Best for bi-directional, low-latency messaging
- Requires stateful infrastructure / sticky sessions typically

Example (pseudo):
```text
ws = new WebSocket('wss://api.example.com/realtime');
ws.send(JSON.stringify({ subscribe: 'orders' }));
ws.onmessage = (msg) => { /* handle */ };
```

## Server-Sent Events (SSE)

- One-way server-to-client event stream over HTTP
- Simpler than WebSockets for push notifications
- Auto-reconnect, event IDs for resume

Example:
```http
GET /events
Accept: text/event-stream

200 OK
Content-Type: text/event-stream

event: order
id: 12345
data: {"status":"paid","order_id":"ord_1"}

retry: 5000
```

## Choosing

- Notifications/feeds: SSE
- Chat/gaming/collab: WebSockets
- Legacy/simple: long polling

## 🎯 Interview Questions & Answers

### Q: When should you choose SSE over WebSockets?
**Answer:** Choose SSE when data flows mainly from server to client, such as notifications, feeds, progress updates or live dashboards. SSE is plain HTTP, so it works with existing proxies, load balancers, authentication and HTTP/2 multiplexing, and the browser's `EventSource` reconnects automatically and resumes with `Last-Event-ID`. Client-to-server actions can still use ordinary REST calls. Choose WebSockets when you need frequent, low-latency messages in both directions (chat, multiplayer games, collaborative editing) or binary data, since SSE is text-only. Over HTTP/1.1, browsers allow only about six connections per origin, which limits SSE across many tabs; HTTP/2 removes that limit.

### Q: How do you scale WebSockets horizontally?
**Answer framework:**

1. **Load-balance long-lived connections:** use an L4 or WebSocket-aware L7 load balancer with long idle timeouts; sticky sessions matter mainly for fallback transports such as long polling or for in-memory session state.
2. **Fan out through a broker:** each connection lives on one node, so publish messages through Redis Pub/Sub, NATS or Kafka and let every node deliver to its local subscribers.
3. **Externalize state:** keep presence, subscriptions and session data in a shared store, so any node can serve a client after it reconnects.
4. **Plan for reconnect storms:** clients reconnect with exponential backoff and jitter, and deploys drain connections gradually instead of all at once.
5. **Size by connections, not requests:** monitor open connections, memory per connection and file-descriptor limits, and use ping/pong heartbeats to detect dead peers.

### Q: How do you resume real-time streams after a disconnect?
**Answer:** Give every event a monotonically increasing ID or cursor, and have the client send the last ID it processed when it reconnects so the server can replay what it missed. SSE builds this in: the server sets `id:` on each event, the browser's `EventSource` sends `Last-Event-ID` on reconnect, and `retry:` sets the reconnect delay. For WebSockets or long polling you implement the same idea yourself, for example with `?cursor=abcd`. Keep a bounded replay log, such as a time window in Redis Streams or Kafka, and tell clients whose cursor is too old to resync through the REST API. Clients should deduplicate by event ID.

### Q: How do you secure and authenticate real-time connections?
**Answer:** Run everything over TLS (`wss://` or HTTPS), authenticate when the connection opens, and authorize every channel subscription separately. The browser `WebSocket` and `EventSource` APIs can't set an `Authorization` header, so common options are a session cookie combined with an `Origin` check, or a short-lived, single-use ticket obtained from an authenticated REST call and passed on connect; avoid long-lived tokens in URLs, where they leak into logs. Validating `Origin` on the upgrade blocks cross-site WebSocket hijacking. Because connections outlive tokens, recheck or close them when credentials expire or are revoked, and enforce message size and rate limits per connection.

### Q: What are the trade-offs of long polling under load?
**Answer:** Long polling is simple and passes through almost any proxy, but under load it costs more than streaming because every delivered response is followed by a new HTTP request with full headers, authentication and routing. Each waiting client holds a connection, and on thread-per-request servers also a thread, so capacity runs out sooner; event-driven servers cope better. Frequent updates cause constant reconnects, and clients that time out together create synchronized request spikes unless timeouts are jittered. Events that arrive between polls must be buffered and wait for the next request. Keep timeouts below proxy and load-balancer idle limits, and use cursors so no events are lost.
