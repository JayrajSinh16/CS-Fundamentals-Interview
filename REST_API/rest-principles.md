# REST Principles & Constraints

REST (Representational State Transfer) is an architectural style defined by Roy Fielding in 2000. It provides a set of constraints that, when applied, create scalable, maintainable, and loosely coupled web services. Understanding these constraints is fundamental to designing true RESTful APIs.

## The 6 REST Constraints

### 1. Client-Server Architecture
- **Separation of concerns**: Client handles UI/user experience, server handles data storage and business logic
- **Independence**: Client and server can evolve independently
- **Scalability**: Server can serve multiple clients

```
Client (Browser, Mobile App) ←→ Server (API, Database)
```

### 2. Stateless
- **No session state**: Server doesn't store client context between requests
- **Self-contained requests**: Each request contains all information needed to process it
- **Scalability**: Easier to scale horizontally, any server can handle any request

```http
# Each request is independent and complete
GET /api/users/123
Authorization: Bearer eyJhbGciOiJIUzI1NiIs...
Accept: application/json
```

### 3. Cacheable
- **Response caching**: Responses should be explicitly marked as cacheable or non-cacheable
- **Performance**: Reduces client-server interactions
- **Network efficiency**: Reduces bandwidth usage

```http
HTTP/1.1 200 OK
Cache-Control: max-age=3600, public
ETag: "123456789"
Last-Modified: Wed, 21 Oct 2015 07:28:00 GMT
```

### 4. Uniform Interface
Four sub-constraints that define how client and server interact:

**a) Resource Identification (URIs)**
```http
GET /api/users/123        # Specific user
GET /api/users/123/posts  # User's posts
```

**b) Resource Manipulation through Representations**
```http
PUT /api/users/123
Content-Type: application/json

{
  "name": "John Doe",
  "email": "john@example.com"
}
```

**c) Self-Descriptive Messages**
```http
POST /api/users
Content-Type: application/json
Accept: application/json

{
  "name": "Jane Doe",
  "email": "jane@example.com"
}
```

**d) Hypermedia as Engine of Application State (HATEOAS)**
```json
{
  "id": 123,
  "name": "John Doe",
  "links": {
    "self": "/api/users/123",
    "posts": "/api/users/123/posts",
    "edit": "/api/users/123"
  }
}
```

### 5. Layered System
- **Hierarchical layers**: Client can't tell if connected directly to server or intermediary
- **Intermediaries**: Load balancers, proxies, gateways, caches
- **Encapsulation**: Each layer only knows about immediate layers

```
Client → CDN → Load Balancer → API Gateway → Microservice → Database
```

### 6. Code on Demand (Optional)
- **Executable code**: Server can send executable code to client
- **Dynamic functionality**: Extend client functionality without updating
- **Examples**: JavaScript, Java applets (rarely used in modern APIs)

## REST Maturity Model (Richardson Model)

### Level 0: HTTP as Transport
```http
POST /api/endpoint
<request>getUserData</request>
```

### Level 1: Resources
```http
GET /api/users/123
POST /api/users
```

### Level 2: HTTP Verbs
```http
GET /api/users/123      # Read
POST /api/users         # Create
PUT /api/users/123      # Update
DELETE /api/users/123   # Delete
```

### Level 3: Hypermedia Controls (HATEOAS)
```json
{
  "id": 123,
  "name": "John Doe",
  "_links": {
    "self": {"href": "/api/users/123"},
    "edit": {"href": "/api/users/123", "method": "PUT"},
    "delete": {"href": "/api/users/123", "method": "DELETE"}
  }
}
```

## Practical Examples

### RESTful User Management API

**Create User**
```http
POST /api/users
Content-Type: application/json

{
  "name": "John Doe",
  "email": "john@example.com",
  "role": "developer"
}

Response: 201 Created
Location: /api/users/123
{
  "id": 123,
  "name": "John Doe",
  "email": "john@example.com",
  "role": "developer",
  "created_at": "2025-08-27T10:30:00Z"
}
```

**Get User**
```http
GET /api/users/123
Accept: application/json

Response: 200 OK
{
  "id": 123,
  "name": "John Doe",
  "email": "john@example.com",
  "role": "developer",
  "last_login": "2025-08-27T09:15:00Z"
}
```

**Update User**
```http
PUT /api/users/123
Content-Type: application/json

{
  "name": "John Smith",
  "email": "john.smith@example.com",
  "role": "senior_developer"
}

Response: 200 OK
{
  "id": 123,
  "name": "John Smith",
  "email": "john.smith@example.com",
  "role": "senior_developer",
  "updated_at": "2025-08-27T10:45:00Z"
}
```

**Delete User**
```http
DELETE /api/users/123

Response: 204 No Content
```

### Collection Operations
```http
# Get all users with filtering
GET /api/users?role=developer&status=active&page=1&limit=20

# Search users
GET /api/users?search=john&sort=created_at&order=desc

Response: 200 OK
{
  "data": [
    {
      "id": 123,
      "name": "John Doe",
      "email": "john@example.com"
    }
  ],
  "pagination": {
    "page": 1,
    "limit": 20,
    "total": 156,
    "pages": 8
  }
}
```

## Common Mistakes to Avoid

### 1. Using Verbs in URLs
```http
# Wrong
POST /api/createUser
GET /api/getUser/123
POST /api/updateUser/123

# Correct
POST /api/users
GET /api/users/123
PUT /api/users/123
```

### 2. Exposing Internal Structure
```http
# Wrong
GET /api/users/123/database_id/456

# Correct
GET /api/users/123
```

### 3. Not Using HTTP Status Codes Properly
```http
# Wrong
POST /api/users
{
  "status": "error",
  "message": "User already exists"
}
200 OK

# Correct
POST /api/users
{
  "error": "User already exists",
  "code": "USER_EXISTS"
}
409 Conflict
```

### 4. Breaking Stateless Constraint
```http
# Wrong - Server remembers session state
GET /api/users/next  # Depends on previous request

# Correct - Self-contained request
GET /api/users?page=2&limit=10
```

### 5. Inconsistent Resource Naming
```http
# Wrong
GET /api/user/123
GET /api/users-list
GET /api/getUserPosts/123

# Correct
GET /api/users/123
GET /api/users
GET /api/users/123/posts
```

## 🎯 Interview Questions & Answers

### Q: What are the 6 REST constraints and why are they important?
**Answer:** The six REST constraints are client-server, stateless, cacheable, uniform interface, layered system and code on demand, and only code on demand is optional. Each one buys a specific property: client-server lets the UI and the server evolve separately, statelessness lets any server handle any request, caching cuts latency and load, the uniform interface makes every resource behave the same way, and layering lets proxies, gateways and CDNs sit in between transparently. Together they make large distributed systems scalable, evolvable and loosely coupled.

### Q: Explain the difference between stateful and stateless communication.
**Answer:** In stateless communication every request carries all the information the server needs, so the server keeps no client session between requests; in stateful communication the server remembers context from earlier requests, such as a login session or a cursor position. Stateless servers are easier to scale horizontally and to recover after failures, because any instance can handle any request. The cost is larger requests, for example sending a token on every call. REST statelessness concerns session state only: resource state stored in a database is expected.

### Q: What is HATEOAS and why is it considered the highest level of REST maturity?
**Answer:** HATEOAS (Hypermedia as the Engine of Application State) means responses contain links and controls that tell the client what it can do next, so the client navigates the API by following links instead of building URLs from hard-coded rules. It is Level 3 of the Richardson Maturity Model because it is the REST constraint most APIs skip, and it gives the loosest coupling: the server can change URLs or withdraw actions, such as removing a `cancel` link once an order ships, without breaking clients. Formats such as HAL, JSON:API and Siren standardize the link structure.

### Q: How does the Uniform Interface constraint improve API design?
**Answer:** The uniform interface makes every resource work the same way, so clients learn one set of rules instead of a custom protocol per endpoint. Resources are identified by URIs, changed by sending representations, described by self-descriptive messages (method, status code, `Content-Type`), and connected through hypermedia links. Because GET, PUT and DELETE mean the same thing everywhere, generic components such as caches, proxies, gateways and HTTP client libraries work with any API without knowing its domain. Fielding notes the trade-off: a standardized form can be less efficient than a format tuned to one application.

### Q: What makes an API truly RESTful rather than just REST-like?
**Answer:** A truly RESTful API meets all the required REST constraints, including hypermedia (HATEOAS), while a REST-like API uses resource URIs, HTTP methods and status codes but leaves out hypermedia controls. In Richardson Maturity Model terms, most production APIs sit at Level 2, and their clients rely on out-of-band documentation to know which URLs and actions exist. Roy Fielding has stated that an API that is not driven by hypertext is not REST. Level 2 is often a sensible pragmatic choice, but it is not fully RESTful by the original definition.

### Q: How does the cacheable constraint improve API performance?
**Answer:** The cacheable constraint requires responses to be labelled as cacheable or not, so clients, CDNs and proxies can reuse stored responses instead of asking the server again. A header such as `Cache-Control: max-age=3600` lets a cache answer without contacting the origin at all, and validators (`ETag`, `Last-Modified`) let it revalidate cheaply with a conditional request that returns `304 Not Modified` and no body. This lowers latency, server load and bandwidth. The risk is stale or leaked data, so mark user-specific responses `private` and sensitive ones `no-store`.

### Q: Why is the layered system constraint important for modern APIs?
**Answer:** The layered system constraint lets you place intermediaries such as CDNs, load balancers, API gateways and security proxies between client and server without the client knowing or changing. Each layer sees only its neighbours, so you can add caching, TLS termination, rate limiting or authentication, or split a backend into microservices, behind a stable interface. The cost is extra hops and latency, which shared caches can offset. Layering works because REST messages are stateless and self-descriptive, so an intermediary can process each one on its own.

### Q: What are the benefits of the client-server constraint?
**Answer:** The client-server constraint separates user-interface concerns from data storage and business logic, so each side can evolve, deploy and scale independently. One API can serve a web app, mobile apps and third-party integrations, and a client team can redesign its UI without server changes as long as the interface contract holds. The server also becomes simpler, because it no longer handles presentation. The price is that the interface between them, the API, becomes a contract you must keep stable and version carefully.

### Q: How do you design URLs that follow REST principles?
**Answer framework:**

1. **Use nouns for resources:** `/users` and `/orders/42`, not `/getUser` or `/createOrder`; the HTTP method supplies the verb.
2. **Use plural collections with IDs:** `GET /users` lists users and `GET /users/123` fetches one.
3. **Show real relationships with shallow nesting:** `/users/123/posts` is clear, but nesting deeper than one or two levels gets hard to use.
4. **Put filtering, sorting and pagination in the query string:** `/users?role=admin&sort=-created_at&page=2`.
5. **Stay consistent and hide implementation details:** lowercase, hyphenated words, no file extensions such as `.php`, and no internal names such as database tables.

### Q: What's the difference between REST and RESTful?
**Answer:** REST is the architectural style, the set of constraints Roy Fielding described in his 2000 dissertation, while RESTful is the adjective for a system that follows those constraints. So you build a RESTful API in the REST style. In everyday use, "REST API" and "RESTful API" are interchangeable and usually describe HTTP APIs with resources, methods and status codes, whether or not they use hypermedia. REST itself is not tied to HTTP or JSON, even though HTTP is by far its most common implementation.
