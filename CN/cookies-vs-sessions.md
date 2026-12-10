# Cookies vs Sessions

Brief: HTTP is stateless, so web apps add state with **cookies**: small name=value pairs that the server sets with `Set-Cookie` and the browser sends back in a `Cookie` header on matching requests. A **session** keeps the user's state on the server and stores only a random session ID in a cookie. The alternative is a stateless signed token such as a JWT. Most cookie security comes down to the Secure, HttpOnly and SameSite attributes, together with regenerating the session ID at login.

## Detailed Theory

### HTTP Is Stateless
- Each request stands alone. Nothing in HTTP says two requests come from the same user: keep-alive reuses a TCP connection but carries no identity, and a load balancer may send consecutive requests to different servers.
- Ways to carry state: cookies (managed and sent automatically by the browser), tokens in a header (`Authorization: Bearer ...`), or URL parameters (they leak through logs, history and Referer, so never put secrets there).

### Cookie Mechanics
```
Server response:
HTTP/1.1 200 OK
Set-Cookie: sid=9f2c1e7ab04d; Path=/; Max-Age=1800; Secure; HttpOnly; SameSite=Lax
Set-Cookie: theme=dark; Path=/; Max-Age=31536000

Every later matching request:
GET /cart HTTP/1.1
Host: shop.example.com
Cookie: sid=9f2c1e7ab04d; theme=dark
```
- Each cookie gets its own `Set-Cookie` header. The browser sends back **only `name=value` pairs**, never the attributes.
- Name + Domain + Path identify a cookie: setting it again overwrites it. To delete one, set the same name/Domain/Path with `Max-Age=0` or an `Expires` in the past.

### Attributes
| Attribute | Effect | Notes |
|-----------|--------|-------|
| `Domain` | Omitted: **host-only** (exact host). `Domain=example.com`: that host **and all subdomains** | Setting it widens scope. A host may name only itself or a parent, never a public suffix (`com`, `github.io`) |
| `Path` | Sent only for URLs under this path prefix | Convenience, not a security boundary |
| `Expires` / `Max-Age` | Absolute date / seconds from now; `Max-Age` wins if both are present | Neither present: a session cookie |
| `Secure` | Sent only over HTTPS | Modern browsers also stop `http://` pages from setting or overwriting Secure cookies |
| `HttpOnly` | Not readable from JavaScript (`document.cookie`) | Limits cookie theft through XSS; the cookie is still sent with requests |
| `SameSite` | `Strict` / `Lax` / `None`: whether the cookie is sent on cross-site requests | Chromium-based browsers default to `Lax` when it is missing; `None` requires `Secure` |

- **Prefixes**: a cookie named `__Host-sid` is accepted only if it is `Secure`, has `Path=/` and has no `Domain`, which locks it to one host. Use it for session cookies. `__Secure-` requires only `Secure`.

### SameSite
- "Site" means the registrable domain (eTLD+1). `app.example.com` and `api.example.com` are **same-site** even though they are different origins, while `example.com` and `evil.com` are cross-site.

| Value | Cross-site top-level navigation (link click, GET) | Cross-site POST form, iframe, image, fetch | Typical use |
|-------|---------------------------------------------------|--------------------------------------------|-------------|
| `Strict` | Not sent | Not sent | High-value apps; a user arriving from an external link looks logged out |
| `Lax` | Sent (safe methods such as GET) | Not sent | Sensible default for session cookies |
| `None; Secure` | Sent | Sent | Third-party embeds, cross-site widgets/SSO; needs CSRF tokens |

- Do not rely on the default: browsers differ, so always set `SameSite` explicitly. Separately, Safari blocks third-party cookies by default and Firefox partitions them per site.

### Session vs Persistent Cookies
- **Session cookie**: has no `Expires`/`Max-Age` and is deleted when the browser session ends. A browser's "continue where you left off" feature may restore it.
- **Persistent cookie**: survives restarts until it expires. Used for "remember me" and preferences.
- Either kind can carry a server-side session ID. The cookie's lifetime and the server session's lifetime are set independently.

### Server-Side Sessions
```
Browser                         App server                         Redis
  | POST /login (user, pass)        |                                 |
  |-------------------------------->| verify password                 |
  |                                 | sid = 256 random bits           |
  |                                 | SET sess:<sid> {uid:42} EX 1800 |
  |                                 |-------------------------------->|
  | 200  Set-Cookie: sid=<sid>; Secure; HttpOnly; SameSite=Lax        |
  |<--------------------------------|                                 |
  | GET /cart   Cookie: sid=<sid>   |                                 |
  |-------------------------------->| GET sess:<sid>                  |
  |                                 |-------------------------------->|
  |                                 |<----------------- {uid:42} -----|
  | 200 (cart for user 42)          |                                 |
  |<--------------------------------|                                 |
  | POST /logout                    | DEL sess:<sid>  (instant revoke)|
  | Set-Cookie: sid=; Max-Age=0     |-------------------------------->|
```
- The session ID is opaque and random: at least 128 bits from a CSPRNG (e.g. `secrets.token_urlsafe(32)`). Never derive it from the user ID or a timestamp.
- The server keeps the user ID, roles, CSRF token, cart and similar data. Use both an **idle timeout** (sliding expiry) and an **absolute timeout**.

| Store | Pros | Cons |
|-------|------|------|
| In-process memory | Fastest, no setup | Lost on restart; not shared between instances, so it needs sticky sessions |
| Redis / Memcached | Fast, shared, built-in TTL | Extra infrastructure that must be highly available (Memcached has no persistence) |
| Database | Durable, queryable ("log out all my devices") | Slower; expired rows need cleanup |
| Signed cookie ("client-side session", e.g. Flask's default) | No server storage | 4 KB limit; a single session cannot be revoked; readable unless also encrypted |

**Scaling across servers**
- **Sticky sessions** (load balancer affinity by cookie or source-IP hash): simple and needs no shared store, but load becomes uneven, sessions die with their instance, and autoscaling and rolling deploys get harder.
- **Shared store** (Redis/DB): any instance can serve any request. The store becomes a critical dependency, so replicate it and watch its latency.
- **Stateless tokens**: no store at all, at the cost of revocation (next table).

### Sessions vs JWT (Stateless Tokens)
A JWT is `header.payload.signature`, base64url-encoded. It is signed (and readable by anyone), not encrypted. Details: [JWT Tokens](../REST_API/jwt-tokens.md).

| Aspect | Server-side session | JWT / stateless token |
|--------|---------------------|-----------------------|
| Where state lives | Server store; the client holds an opaque ID | Claims inside the token; the server holds only the key |
| Per-request cost | Store lookup | Signature check, no lookup |
| Logout / revocation | Delete the record: **immediate** | **Hard**: valid until `exp`. Needs short expiry + refresh tokens, or a denylist (which brings state back) |
| Freshness | Role or permission changes apply at once | Claims stay stale until the token is reissued |
| Size | ~32-byte ID | Hundreds of bytes to several KB |
| Scaling | Shared store or sticky sessions | Any server or service holding the key; suits microservices and cross-domain SSO |
| Transport | Cookie (automatic; CSRF risk) | Usually `Authorization: Bearer` (no CSRF, but JS-readable storage means XSS exposure), or a cookie |
| Typical use | Server-rendered web apps | APIs, mobile apps, service-to-service, federation |

- **JWT pros**: no session store, horizontal scaling, verifiable by many services, self-contained claims. **Cons**: revocation, stale claims, size, and implementation pitfalls (accepting `alg: none`, weak HMAC secrets, storing sensitive data in a readable payload).
- Common hybrid: short-lived access JWTs (minutes) plus a server-stored, rotating refresh token in an HttpOnly cookie. See [Authentication & Authorization](../REST_API/authentication-authorization.md).

### Cookies vs localStorage
| | Cookie | localStorage |
|--|--------|--------------|
| Capacity | About 4 KB per cookie | Typically about 5 MB per origin (browser-dependent) |
| Sent automatically | Yes, on every matching request | No; JavaScript must attach it |
| JavaScript access | Yes, unless `HttpOnly` | Always |
| Expiry | `Expires`/`Max-Age` or end of session | Until cleared (`sessionStorage`: until the tab closes) |
| Scope | Domain + Path (can include subdomains) | Exact origin (scheme + host + port) |
| XSS | `HttpOnly` prevents theft | Token readable and stealable |
| CSRF | Exposed (auto-sent); mitigate with SameSite and tokens | Not exposed |

For browser sessions, an `HttpOnly; Secure; SameSite` cookie is generally safer than a token in localStorage. XSS is still game over in both cases, because injected script can make authenticated requests from the page.

### Security
- **Session fixation**: the attacker gets a valid session ID and plants it in the victim's browser, for example through a URL parameter the app accepts or a cookie set from a compromised subdomain. After the victim logs in, the attacker's copy of the ID is authenticated. **Fix: regenerate the session ID on login and on every privilege change, and invalidate the old one.** Also never accept session IDs from URLs, reject IDs the server did not issue, and use the `__Host-` prefix.
- **Session hijacking**: the ID is stolen through XSS, sniffing over HTTP, logs or Referer leaks, or malware. Defences: `HttpOnly`, `Secure` + HSTS, never putting IDs in URLs, short idle timeouts, re-authentication for sensitive actions, and rotating the ID periodically.
- **XSS**: `HttpOnly` stops script from reading the cookie, but not from riding the session. The real fixes are output encoding, Content Security Policy and sanitisation.
- **CSRF**: the browser attaches cookies to requests that another site triggers, as in this page on evil.example, loaded while the victim is logged in to bank.example:
```html
<form action="https://bank.example/transfer" method="POST">
  <input type="hidden" name="to" value="attacker">
  <input type="hidden" name="amount" value="1000">
</form>
<script>document.forms[0].submit()</script>
```
**CSRF defences**:
- `SameSite=Lax` or `Strict`: the session cookie is not sent on this cross-site POST.
- An **anti-CSRF token**: a random value tied to the session, embedded in forms or headers and checked on every state-changing request.
- Checking the `Origin` or `Sec-Fetch-Site` header.
- Never changing state on GET, since Lax still sends cookies on top-level GETs.
- SameSite does not stop attacks from a sibling subdomain, which counts as same-site.

### Size Limits
- About **4 KB per cookie**, counting name, value and attributes. RFC 6265 asks browsers to support at least 4096 bytes per cookie, 50 cookies per domain and 3000 in total. Real limits vary, and browsers silently drop oversized cookies.
- Every matching cookie travels on every request, images and CSS included. Servers cap header size, so too many or too large cookies produce `431 Request Header Fields Too Large`, or `400` in nginx ("Request Header Or Cookie Too Large"). Store an ID in the cookie and keep the data on the server.

## Practical Example: Session Cookies with Python's Standard Library
```python
import secrets
import time
from http.cookies import SimpleCookie

SESSION_TTL = 1800                    # 30-minute idle timeout
sessions = {}                         # sid -> {"user": ..., "expires": ...}; use Redis/DB in production

def set_cookie_header(sid, max_age=SESSION_TTL):
    c = SimpleCookie()
    c["sid"] = sid
    m = c["sid"]
    m["path"] = "/"
    m["max-age"] = max_age
    m["secure"] = True
    m["httponly"] = True
    m["samesite"] = "Lax"
    return c.output()                 # "Set-Cookie: sid=...; HttpOnly; ..."

def login(user, old_sid=None):
    sessions.pop(old_sid, None)       # drop any pre-login session (fixation defence)
    sid = secrets.token_urlsafe(32)   # new ID: 256 bits from a CSPRNG
    sessions[sid] = {"user": user, "expires": time.time() + SESSION_TTL}
    return set_cookie_header(sid)

def current_user(cookie_header):
    c = SimpleCookie()
    c.load(cookie_header)             # parse the request's Cookie: header
    sid = c["sid"].value if "sid" in c else None
    s = sessions.get(sid)
    if not s or s["expires"] < time.time():
        sessions.pop(sid, None)
        return None
    s["expires"] = time.time() + SESSION_TTL   # sliding expiry
    return s["user"]

def logout(cookie_header):
    c = SimpleCookie()
    c.load(cookie_header)
    if "sid" in c:
        sessions.pop(c["sid"].value, None)     # server-side revocation is instant
    return set_cookie_header("", max_age=0)    # tell the browser to delete it

hdr = login("alice", old_sid="attacker-planted-id")
print(hdr)
sid = SimpleCookie(hdr.split(": ", 1)[1])["sid"].value
req = f"sid={sid}; theme=dark"                 # what the browser sends back
print("user:", current_user(req))
print(logout(req))
print("after logout:", current_user(req))
```
Output (the ID is random on each run):
```
Set-Cookie: sid=yZ7yJ2-svqZi5xjKPucaXnhEPV8aLkiVsKHcCPHWRvg; HttpOnly; Max-Age=1800; Path=/; SameSite=Lax; Secure
user: alice
Set-Cookie: sid=""; HttpOnly; Max-Age=0; Path=/; SameSite=Lax; Secure
after logout: None
```

## Interview Questions

1. **Q: HTTP is stateless. How do cookies and sessions add state?**
   **A:** The server sends `Set-Cookie`, and the browser returns the cookie in a `Cookie` header on every matching request. With sessions, that cookie holds only a random ID, and the server looks up the user's state in its own store under that ID.

2. **Q: What is the difference between a cookie and a session?**
   **A:** A cookie is a small piece of client-side storage that is sent automatically with requests. A session is server-side state, usually referenced by a session-ID cookie. Sessions keep data private and instantly revocable; cookies alone (or signed client-side sessions) expose data to the client and are limited to about 4 KB.

3. **Q: Explain the Secure, HttpOnly and SameSite attributes.**
   **A:** `Secure` sends the cookie only over HTTPS. `HttpOnly` hides it from JavaScript, which limits theft through XSS. `SameSite` controls whether the cookie accompanies cross-site requests: `Strict` never, `Lax` only on top-level GET navigations, and `None` always, which requires `Secure`.

4. **Q: What is the difference between a session cookie and a persistent cookie?**
   **A:** A session cookie has no `Expires`/`Max-Age` and disappears when the browser session ends. A persistent cookie lives until its expiry, even across restarts. Neither is the same thing as a server-side session's lifetime, which the server enforces separately.

5. **Q: How do you prevent session fixation?**
   **A:** Issue a new session ID on login and on every privilege change, and destroy the old one so that any ID planted before authentication becomes worthless. Also refuse session IDs passed in URLs and use `__Host-` cookies so that subdomains cannot inject one.

6. **Q: What are the pros and cons of JWTs compared with sessions?**
   **A:** Pros: stateless verification with no lookup, easy horizontal scaling, and usable across services and domains. Cons: a JWT cannot be revoked before `exp` without a denylist, its claims go stale, it is larger, and its payload is readable. Mitigate with short-lived access tokens plus revocable refresh tokens.

7. **Q: How do you log out a user who holds a JWT?**
   **A:** Delete it on the client and revoke the refresh token on the server. The access token stays valid until it expires, unless you keep a denylist of token IDs (`jti`) checked on each request, which reintroduces server state. That is why access tokens are kept short-lived.

8. **Q: How do you scale sessions across many servers?**
   **A:** Either use sticky sessions, where the load balancer pins a user to one instance (simple, but uneven load, and sessions are lost when an instance dies), or a shared store such as Redis or a database that every instance reads. The other option is stateless tokens, which need no store but make revocation harder.

9. **Q: What is CSRF and how do you prevent it?**
   **A:** Another site makes the victim's browser send an authenticated request, because cookies are attached automatically. Prevent it with `SameSite=Lax`/`Strict`, anti-CSRF tokens checked on state-changing requests, and Origin checks, and never change state on GET. Bearer tokens sent in a header are not exposed to CSRF, because the browser does not attach them automatically.

10. **Q: In a SPA, should tokens live in localStorage or a cookie?**
    **A:** An `HttpOnly; Secure; SameSite` cookie is usually preferred, because script cannot read it, though you then need CSRF defences. localStorage is immune to CSRF, but any XSS can steal the token. In both cases XSS can still act as the user, so preventing XSS matters most.

11. **Q: What are cookie size limits, and what happens when you exceed them?**
    **A:** About 4 KB per cookie; RFC 6265 asks for at least 50 cookies per domain. Oversized cookies are silently dropped by the browser, and too many cookies can exceed server header limits, giving 431 or 400 responses. Keep only an ID in the cookie.

12. **Q: What is the difference between omitting Domain and setting `Domain=example.com`?**
    **A:** Omitting it makes a host-only cookie, sent only to the exact host that set it. Setting `Domain=example.com` sends it to example.com and every subdomain, which widens exposure. Omitting Domain is therefore the safer choice for session cookies.

## Related Topics
- [HTTP/HTTPS](./http-https.md) - request/response headers and why HTTP is stateless
- [JWT Tokens](../REST_API/jwt-tokens.md) - token structure, signing and validation in depth
- [Authentication & Authorization](../REST_API/authentication-authorization.md) - session vs token auth flows, refresh tokens
- [SSL/TLS](./ssl-tls.md) - why Secure cookies and HSTS depend on HTTPS
- [Load Balancing](./load-balancing.md) - sticky sessions vs a shared session store
