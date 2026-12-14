# Search & Complex Queries

Provide search capabilities beyond simple filtering when needed.

## Options

- Simple search: q=term across key fields
- Advanced filters: multiple fields, ranges, boolean ops
- Full-text search: integrate with Elasticsearch/OpenSearch
- Facets and aggregations for analytics

## Examples

```http
# Simple
GET /api/products/search?q=laptop

# Advanced
GET /api/products/search?brand=apple&price_min=1000&price_max=2000&sort=-rating

# Full-text with facets (backend powered)
GET /api/products/search?q=ultrabook&facets=brand,price_range

200 OK
{
  "results": [ /* products */ ],
  "facets": {
    "brand": [{ "value": "Apple", "count": 42 }, { "value": "Dell", "count": 31 }],
    "price_range": [{ "value": "1000-1500", "count": 50 }]
  },
  "total": 1234
}
```

## Considerations

- Relevance scoring and tie-breaking
- Pagination and deep paging issues
- Caching search results (keyed by query)
- Security: field allow-lists, query parsing

## 🎯 Interview Questions & Answers

### Q: When should you add a dedicated search endpoint instead of filters on a collection?
**Answer:** Keep simple filters on the collection, such as `GET /products?brand=apple&sort=-price`, when clients match exact fields, and add a dedicated search endpoint when you need full-text matching, relevance ranking, facets, typo tolerance or complex boolean queries. Search often runs on a separate engine such as Elasticsearch or OpenSearch, with its own index, eventual consistency and result shape (scores, highlights, facets), and a separate endpoint makes those semantics explicit. When a query is too large or complex for a URL, `POST /products/search` with a JSON body is a common choice, at the cost of normal HTTP caching.

### Q: How do you design facet and aggregation responses?
**Answer:** Return facets in a separate object next to the results, keyed by field, with each bucket giving a value, a display label and a count. Let clients request facets explicitly (`facets=brand,price_range`) and cap the number of buckets per facet. Compute counts for the current query, usually excluding a facet's own filter so users can still see and pick alternative values, and say whether counts are exact or approximate, since search engines may approximate them at scale. Mark which buckets are selected, keep stable machine values for filtering separate from labels, and give range buckets explicit `from` and `to` bounds.

### Q: How do you avoid deep-paging performance problems in search?
**Answer:** Replace offset pagination with cursor (keyset) pagination and cap how deep offsets can go. With a large offset, the database or search engine must still find and sort every skipped row, so latency grows with page depth; Elasticsearch, for example, limits `from + size` to 10,000 hits by default. A cursor encodes the sort values of the last result, using `search_after` in Elasticsearch or `WHERE (created_at, id) < (?, ?)` in SQL, so every page costs about the same. Return an opaque `next_cursor`, always add a unique tie-breaker to the sort, and serve full exports through a point-in-time or scroll API or an async export job.

### Q: How do you secure complex search query parsing?
**Answer:** Parse queries into a restricted internal structure and build backend queries from it, never by concatenating user input into SQL or a search DSL. Allow-list searchable, filterable and sortable fields and operators, validate types and ranges, use parameterized SQL, and reject unknown parameters with `400`. Limit cost by capping query length, number of clauses, nesting depth, page size and wildcard or regex use, and set query timeouts, since expensive queries are a denial-of-service vector. Apply authorization filters such as tenant and visibility on the server for every query, and don't expose the raw Elasticsearch query DSL to clients.

### Q: How do you measure and tune search relevance?
**Answer:** Measure relevance with offline judgment sets and online user behavior, and ship ranking changes only when those measures improve. Offline, build a set of representative queries with graded relevant results and compute metrics such as precision@k, MRR or nDCG for each ranking change. Online, track click-through rate, zero-result rate, query reformulations and conversions, and A/B test changes. Tune with field boosts, synonyms, analyzers and stemming, typo tolerance, freshness or popularity signals and tie-breaking rules, and use the engine's explain output to understand scores. Review zero-result and low-click queries regularly.
