# Filtering & Sorting

APIs should provide flexible filtering and sorting while staying secure and predictable.

## Filtering Patterns

- Simple equality: ?status=active
- Multiple values: ?status=active,pending or repeated params
- Ranges: ?price_min=10&price_max=100
- Dates: ?from=2025-01-01&to=2025-01-31 (use ISO 8601)
- Nested fields: ?customer.id=123

## Sorting

- Single field: ?sort=created_at (asc default)
- Descending: ?sort=-created_at
- Multiple fields: ?sort=created_at,-price

## Examples

```http
GET /api/products?category=books&price_min=10&price_max=50&sort=-rating,price&in_stock=true&limit=20&page=2

200 OK
{
  "data": [ /* products */ ],
  "filters": { "category": "books", "price_min": 10, "price_max": 50, "in_stock": true },
  "sort": ["-rating", "price"],
  "pagination": { "page": 2, "per_page": 20, "total": 523 }
}
```

## Security

- Whitelist filterable and sortable fields
- Validate operators and types
- Prevent SQL injection by using parameterized queries
- Enforce limits to avoid expensive scans

## Advanced

- RSQL/FiQL-like syntax when necessary (document well)
- Sparse fieldsets: ?fields= id,name,price
- Relationship filters: ?seller_id=... or via nested paths

## 🎯 Interview Questions & Answers

### Q: How do you design a consistent filtering API?
**Answer framework:**

1. **Use one convention everywhere:** equality as `?field=value`, multiple values as a comma list or repeated parameters, and ranges with either suffixes (`price_min`, `price_max`) or bracket operators (`price[gte]=10`); pick one style for every endpoint.
2. **Use the API's own names and formats:** filter on the field names that appear in responses, use ISO 8601 for dates, and document which fields support which operators.
3. **Define how filters combine:** different parameters combine with AND, and multiple values of one parameter with OR.
4. **Validate strictly:** reject unknown fields and invalid values with `400` and a clear message instead of silently ignoring them.
5. **Echo and preserve filters:** return the applied filters and keep them in pagination links.

### Q: How do you prevent abuse of filtering and sorting queries?
**Answer:** Allow-list the fields and operators that can be filtered and sorted, ideally only indexed ones, so no request can force a full table scan or reach private columns. Bind values as query parameters and map sort fields to known column names, because `ORDER BY` columns cannot be parameterized. Cap page size, the number of filter terms and the length of value lists, set database statement timeouts, and require a selective filter such as a date range on very large collections. Apply authorization before filtering so filters cannot reveal records the caller may not see, and rate limit expensive searches separately.

### Q: What can go wrong when combining pagination and sorting?
**Answer:** If the sort order is not unique and stable, items repeat or disappear between pages. Sorting only by `created_at` or `price` leaves ties in an undefined order that the database may return differently on each query, so always add a unique tie-breaker such as `id`. With offset pagination, inserts and deletes between requests shift rows, causing duplicates or skipped items; keyset or cursor pagination on (sort key, `id`) avoids that. A cursor is valid only for the sort and filters it was created with, so changing them should restart paging, and sorting on a field that changes while a client pages can still move items between pages.

### Q: How do you implement sparse fieldsets and projections?
**Answer:** Accept a `fields` parameter listing the fields to return, such as `?fields=id,name,price` (or `fields[products]=...` in JSON:API), validate it against an allow-list, and return only those fields. Push the projection down to the database or downstream services so you save work, not just bytes, and always include identity fields such as `id`. Check authorization per field so a projection cannot expose hidden properties (OWASP API3, Broken Object Property Level Authorization). Include the `fields` value in cache keys and define a sensible default set for when it is absent. For deeply nested or highly variable shapes, GraphQL may fit better.

### Q: How would you expose complex search alongside simple filters?
**Answer framework:**

1. **Keep simple filters as query parameters:** `GET /products?category=books&in_stock=true` covers most needs and is cacheable and bookmarkable.
2. **Add a dedicated search endpoint:** for full-text search, relevance ranking, facets or nested boolean logic, use `GET /products/search?q=...`, or `POST /products/search` with a JSON query body when the query is too large or complex for a URL.
3. **Bound the query language:** whether you use RSQL/FIQL strings or a JSON DSL, limit nesting depth, operators and searchable fields.
4. **Back search with a search engine:** route complex queries to a search index such as Elasticsearch or OpenSearch and simple ones to the primary database, and document that search results may lag behind writes.
5. **Keep responses consistent:** use the same pagination style and response envelope for both.
