# URL Design & Resource Naming

Proper URL design is fundamental to creating intuitive and maintainable REST APIs. Well-designed URLs should be self-explanatory, hierarchical, and follow consistent patterns that make the API predictable for developers. This guide covers best practices for URL structure and resource naming conventions.

## URL Design Principles

### 1. Use Nouns, Not Verbs
URLs should represent resources (nouns), not actions (verbs). The HTTP method indicates the action.

```http
# Good - Resource-based URLs
GET    /api/users              # Get all users
POST   /api/users              # Create new user
GET    /api/users/123          # Get specific user
PUT    /api/users/123          # Update user
DELETE /api/users/123          # Delete user

# Bad - Action-based URLs
GET    /api/getUsers
POST   /api/createUser
GET    /api/getUserById/123
PUT    /api/updateUser/123
DELETE /api/deleteUser/123
```

### 2. Use Plural Nouns for Collections
Collections should use plural nouns to indicate they contain multiple resources.

```http
# Good - Plural nouns
GET /api/users                 # Collection of users
GET /api/products              # Collection of products
GET /api/orders                # Collection of orders

# Bad - Singular nouns
GET /api/user
GET /api/product
GET /api/order
```

### 3. Hierarchical Structure for Relationships
Use nested URLs to represent resource relationships and hierarchies.

```http
# User's posts
GET    /api/users/123/posts           # Get all posts by user 123
POST   /api/users/123/posts           # Create new post for user 123
GET    /api/users/123/posts/456       # Get specific post by user
PUT    /api/users/123/posts/456       # Update user's post
DELETE /api/users/123/posts/456       # Delete user's post

# Order items
GET    /api/orders/789/items          # Get all items in order
POST   /api/orders/789/items          # Add item to order
GET    /api/orders/789/items/101      # Get specific order item
PUT    /api/orders/789/items/101      # Update order item
DELETE /api/orders/789/items/101      # Remove item from order

# Company departments and employees
GET /api/companies/456/departments              # Company's departments
GET /api/companies/456/departments/789/employees # Department employees
```

### 4. Use Hyphens, Not Underscores
Use hyphens to separate words in URLs for better readability.

```http
# Good - Hyphens
GET /api/user-profiles
GET /api/order-items
GET /api/shipping-addresses

# Bad - Underscores
GET /api/user_profiles
GET /api/order_items
GET /api/shipping_addresses

# Bad - camelCase
GET /api/userProfiles
GET /api/orderItems
```

### 5. Use Lowercase Letters
URLs should be lowercase for consistency and to avoid case-sensitivity issues.

```http
# Good - Lowercase
GET /api/users/123/profile-settings
GET /api/products/categories

# Bad - Mixed case
GET /api/Users/123/ProfileSettings
GET /api/Products/Categories
GET /api/USERS/123/profile-settings
```

## Resource Naming Conventions

### Collections and Individual Resources
```http
# Collections (plural)
GET    /api/users              # All users
POST   /api/users              # Create user
GET    /api/products           # All products
GET    /api/orders             # All orders

# Individual resources (plural collection + ID)
GET    /api/users/123          # Specific user
PUT    /api/users/123          # Update user
DELETE /api/users/123          # Delete user
GET    /api/products/456       # Specific product
GET    /api/orders/789         # Specific order
```

### Sub-resources and Nested Collections
```http
# One-to-many relationships
GET /api/users/123/posts                    # User's posts
GET /api/users/123/comments                 # User's comments
GET /api/orders/456/items                   # Order items
GET /api/categories/789/products            # Products in category

# Many-to-many relationships
GET /api/users/123/roles                    # User's roles
GET /api/projects/456/contributors          # Project contributors
GET /api/courses/789/students               # Course enrollments

# Deeply nested resources (limit depth)
GET /api/companies/123/departments/456/employees/789
GET /api/users/123/projects/456/tasks/789/comments
```

### Action Resources for Non-CRUD Operations
When you need to perform actions that don't fit CRUD operations, model them as resources.

```http
# User actions
POST /api/users/123/activate               # Activate user account
POST /api/users/123/deactivate             # Deactivate user account
POST /api/users/123/reset-password         # Reset user password
POST /api/users/123/send-notification      # Send notification to user

# Order actions
POST /api/orders/456/cancel                # Cancel order
POST /api/orders/456/ship                  # Ship order
POST /api/orders/456/refund                # Process refund

# System actions
POST /api/system/backup                    # Create system backup
POST /api/system/maintenance-mode          # Enable maintenance mode
POST /api/cache/clear                      # Clear application cache

# Batch operations
POST /api/users/bulk-create                # Create multiple users
POST /api/orders/bulk-update               # Update multiple orders
DELETE /api/products/bulk-delete           # Delete multiple products
```

## URL Patterns and Examples

### Basic CRUD Patterns
```http
# Users resource
GET    /api/users                    # List all users
POST   /api/users                    # Create new user
GET    /api/users/123                # Get user by ID
PUT    /api/users/123                # Update entire user
PATCH  /api/users/123                # Partial user update
DELETE /api/users/123                # Delete user

# Products resource
GET    /api/products                 # List all products
POST   /api/products                 # Create new product
GET    /api/products/abc-123         # Get product by ID/slug
PUT    /api/products/abc-123         # Update product
DELETE /api/products/abc-123         # Delete product
```

### Filtering and Query Parameters
```http
# Filtering collections
GET /api/users?status=active                    # Active users only
GET /api/users?role=admin&status=active         # Active admin users
GET /api/products?category=electronics&in_stock=true

# Pagination
GET /api/users?page=2&limit=20                  # Page 2, 20 per page
GET /api/users?offset=40&limit=20               # Skip 40, take 20

# Sorting
GET /api/users?sort=created_at                  # Sort by creation date
GET /api/users?sort=-created_at                 # Reverse sort (newest first)
GET /api/users?sort=name,created_at             # Multiple sort fields

# Field selection
GET /api/users?fields=id,name,email             # Only specific fields
GET /api/users/123?include=posts,comments       # Include related data

# Search
GET /api/users?search=john                      # Search users
GET /api/products?q=laptop&category=electronics # Complex search
```

### Versioning in URLs
```http
# Version in URL path (common approach)
GET /api/v1/users/123
GET /api/v2/users/123

# Version in subdomain
GET https://v1.api.example.com/users/123
GET https://v2.api.example.com/users/123

# Version in query parameter (less common)
GET /api/users/123?version=1
GET /api/users/123?version=2

# Version in header (preferred)
GET /api/users/123
Accept: application/vnd.myapi.v1+json
```

### File and Media Resources
```http
# File uploads
POST /api/users/123/avatar              # Upload user avatar
POST /api/documents                     # Upload document
POST /api/products/456/images           # Upload product images

# File downloads
GET /api/users/123/avatar               # Download avatar
GET /api/documents/789/download         # Download document
GET /api/reports/456/pdf                # Download PDF report

# Media processing
POST /api/images/123/resize             # Resize image
POST /api/videos/456/convert            # Convert video format
GET  /api/images/123/thumbnails         # Get image thumbnails
```

## Advanced URL Patterns

### Matrix Parameters
```http
# Matrix parameters for complex filtering
GET /api/products;color=red;size=large;brand=nike
GET /api/flights;from=NYC;to=LAX;date=2025-08-27
```

### Resource Aliases and Shortcuts
```http
# Current user shortcut
GET /api/users/me                       # Current authenticated user
GET /api/users/me/profile              # Current user's profile
GET /api/users/me/notifications        # Current user's notifications

# Admin shortcuts
GET /api/admin/dashboard               # Admin dashboard data
GET /api/admin/reports                 # Admin reports
GET /api/admin/users/recent            # Recently registered users
```

### Composite Resources
```http
# Dashboard combining multiple resources
GET /api/dashboard                     # Overall dashboard
GET /api/users/123/dashboard          # User-specific dashboard

# Reports and analytics
GET /api/reports/sales                # Sales report
GET /api/reports/users/activity       # User activity report
GET /api/analytics/products/popular   # Popular products analytics
```

## URL Design Anti-patterns

### 1. Verbs in Resource URLs
```http
# Bad - Verbs in URLs
POST /api/createUser
GET  /api/getAllUsers
PUT  /api/updateUser/123
DELETE /api/deleteUser/123

# Good - Use HTTP methods for actions
POST   /api/users
GET    /api/users
PUT    /api/users/123
DELETE /api/users/123
```

### 2. Deep Nesting
```http
# Bad - Too deeply nested
GET /api/companies/123/departments/456/teams/789/members/101/projects/202

# Good - Limit nesting depth
GET /api/companies/123/departments
GET /api/departments/456/teams
GET /api/teams/789/members
GET /api/members/101/projects
```

### 3. Inconsistent Naming
```http
# Bad - Inconsistent patterns
GET /api/user                    # Singular
GET /api/products               # Plural
GET /api/getOrders              # Verb
GET /api/order_items            # Underscore

# Good - Consistent patterns
GET /api/users
GET /api/products
GET /api/orders
GET /api/order-items
```

### 4. Exposing Implementation Details
```http
# Bad - Implementation details
GET /api/database/users/table
GET /api/cache/products/123
GET /api/microservice/orders

# Good - Abstract interface
GET /api/users
GET /api/products/123
GET /api/orders
```

## Query Parameter Best Practices

### Standard Query Parameters
```http
# Pagination
?page=1&limit=20                # Page-based pagination
?offset=0&limit=20              # Offset-based pagination
?cursor=abc123&limit=20         # Cursor-based pagination

# Sorting
?sort=name                      # Ascending sort
?sort=-created_at               # Descending sort
?sort=name,-created_at          # Multiple fields

# Filtering
?status=active                  # Simple filter
?created_after=2025-01-01       # Date filter
?price_min=100&price_max=500    # Range filter

# Field selection
?fields=id,name,email           # Specific fields only
?include=posts,comments         # Include related data
?exclude=password,internal_id   # Exclude sensitive fields

# Search
?q=search+term                  # General search
?search=john&fields=name,email  # Search specific fields
```

### Complex Query Examples
```http
# E-commerce product search
GET /api/products?
    category=electronics&
    brand=apple&
    price_min=500&
    price_max=2000&
    in_stock=true&
    sort=-rating,price&
    page=1&
    limit=20&
    fields=id,name,price,rating,image_url

# User management with filters
GET /api/users?
    role=admin,moderator&
    status=active&
    created_after=2025-01-01&
    sort=-last_login&
    include=profile,permissions&
    page=2&
    limit=50

# Order reporting
GET /api/orders?
    status=completed&
    date_from=2025-08-01&
    date_to=2025-08-31&
    payment_method=credit_card&
    sort=-total_amount&
    fields=id,customer_name,total_amount,created_at
```

## URL Security Considerations

### 1. Avoid Sensitive Data in URLs
```http
# Bad - Sensitive data in URL
GET /api/users/reset-password?token=secret123&email=user@example.com

# Good - Sensitive data in request body
POST /api/users/reset-password
Content-Type: application/json
{
  "token": "secret123",
  "email": "user@example.com"
}
```

### 2. Validate and Sanitize Parameters
```http
# Validate ID parameters
GET /api/users/123                  # Valid numeric ID
GET /api/users/abc                  # Invalid - return 400

# Prevent path traversal
GET /api/files/../../../etc/passwd  # Block this pattern
GET /api/files/document.pdf         # Allow valid filenames
```

### 3. Use UUIDs for Sensitive Resources
```http
# Better - UUIDs harder to guess
GET /api/users/550e8400-e29b-41d4-a716-446655440000
GET /api/orders/6ba7b810-9dad-11d1-80b4-00c04fd430c8

# Avoid - Sequential IDs expose information
GET /api/users/1                    # Reveals there's only 1 user
GET /api/orders/12345              # Easy to guess other orders
```

## Documentation Examples

### API Documentation Format
```yaml
# OpenAPI/Swagger example
paths:
  /api/users:
    get:
      summary: List users
      parameters:
        - name: page
          in: query
          schema:
            type: integer
            default: 1
        - name: limit
          in: query
          schema:
            type: integer
            default: 20
    post:
      summary: Create user
      requestBody:
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/CreateUserRequest'
              
  /api/users/{userId}:
    get:
      summary: Get user by ID
      parameters:
        - name: userId
          in: path
          required: true
          schema:
            type: string
```

## 🎯 Interview Questions & Answers

### Q: Why should REST URLs use nouns instead of verbs?
**Answer:** REST URLs should name resources, because the HTTP method already says what to do with them. `GET /api/users` and `POST /api/users` reuse one URL with standard meanings, while `/api/getUsers` and `/api/createUser` repeat the method in the path and multiply endpoints. Standard methods also let clients, caches and proxies apply known rules: GET is safe and cacheable, and PUT and DELETE are idempotent.

### Q: How do you handle nested resources in URL design?
**Answer:** Nest a resource under its parent only when it belongs to that parent, as in `/api/users/123/posts`, and keep nesting shallow, typically one or two levels. Once a child has a globally unique ID, give it its own top-level path such as `/api/posts/456`, and express other relationships with query parameters, such as `/api/posts?author_id=123`. Deep paths like `/companies/1/departments/2/teams/3/members/4` are brittle: the client must know every ancestor ID, and moving a child to another parent changes its URL.

### Q: What is the difference between using hyphens and underscores in URLs?
**Answer:** Both are legal URL characters, but hyphens are the usual convention for multi-word path segments, as in `/api/user-profiles`. Hyphens stay readable when a link is underlined, while underscores can disappear under the underline, and Google's URL guidelines recommend hyphens over underscores. For APIs the main point is consistency: pick one style, typically lowercase kebab-case for paths, and use it everywhere. Query parameter names and JSON fields often follow a different convention, such as snake_case or camelCase.

### Q: How should you handle actions that don't fit CRUD operations?
**Answer:** First try to model the action as a change of resource state or as a new resource, and use a POST to an action sub-resource only when that is awkward. Cancelling an order can be `PATCH /api/orders/456` with `{"status": "cancelled"}`, or `POST /api/orders/456/cancellation`, which creates a cancellation record. A controller-style endpoint such as `POST /api/orders/456/cancel` is a widely accepted pragmatic exception. Use POST because such actions are usually neither safe nor idempotent, and never trigger them with GET.

### Q: What are the best practices for URL versioning?
**Answer:** Put only the major version in the path, such as `/api/v1/users`, and change it only for breaking changes; new optional fields or endpoints should not need a new version. Path versioning is the most common choice because it is visible, easy to route and cache, and simple to test in a browser. Header or media-type versioning (`Accept: application/vnd.myapi.v1+json`) keeps URLs stable but is harder to test and cache, and some APIs, such as Azure's, use an `api-version` query parameter. Whichever you choose, apply it consistently and publish a deprecation policy.

### Q: How do you design URLs for filtering and searching?
**Answer:** Use query parameters on the collection URL, because filters, search terms, sorting and pagination change which items you get, not which resource you address. Examples are `GET /api/users?status=active&role=admin`, `GET /api/products?q=laptop` and `GET /api/users?sort=-created_at&limit=20`. Use the same parameter names across endpoints, document and validate the allowed values, and decide whether unknown parameters are ignored or rejected with `400`. For searches that need a rich query language or would exceed URL length limits, `POST /api/products/search` with the criteria in the body is a common pragmatic choice.

### Q: Should you use singular or plural nouns for collections?
**Answer:** Use plural nouns for collections, such as `/api/users`, and the same plural form plus an ID for a single item, such as `/api/users/123`. This is the most widespread convention and keeps paths uniform, so clients never have to guess between `/user/123` and `/users/123`. Singular nouns fit singleton resources that exist once in their context, such as `/api/users/123/profile`. Consistency across the whole API matters more than which form you pick.

### Q: How do you handle file uploads and downloads in URL design?
**Answer:** Treat files as resources or sub-resources, so the URL names the file and the method names the action. `PUT` (or `POST`) `/api/users/123/avatar` uploads a single avatar, `POST /api/documents` creates a new document, and `GET` on the file's URL downloads it. Send bytes as `multipart/form-data` or as a raw body with the correct `Content-Type`, and enforce size and type limits. Downloads should return the right `Content-Type` and, for attachments, `Content-Disposition`. For large files, many APIs return a short-lived pre-signed object-storage URL instead of streaming the bytes through the API.

### Q: What security considerations apply to URL design?
**Answer:** Keep secrets and personal data out of URLs, because URLs end up in server and proxy logs and browser history, and can leak through the `Referer` header. Send tokens in the `Authorization` header and sensitive values in the request body. Validate every path and query parameter for type, format and range, and normalize file paths to block traversal such as `../`. Random IDs such as UUIDs make enumeration harder, but they are not access control: the server must still check that the caller may access each object, or it has Broken Object Level Authorization, the first risk in the OWASP API Security Top 10.

### Q: How do you design URLs for complex queries and reports?
**Answer:** Model each report as a read-only resource and pass its options as query parameters, such as `GET /api/reports/sales?date_from=2025-01-01&date_to=2025-12-31&group_by=month`. That keeps the URL bookmarkable and cacheable. Choose the output format with the `Accept` header, or with a `format` parameter when users need shareable download links. When the criteria are too large or structured for a URL, accept them as JSON in `POST /api/reports/sales/queries`, and for slow reports return `202 Accepted` with a job URL that the client polls for the result.
