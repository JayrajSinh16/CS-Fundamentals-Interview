# Content Negotiation

Content negotiation is a mechanism that allows clients and servers to agree on the most suitable representation of a resource. It enables APIs to serve the same resource in different formats, languages, encodings, or character sets based on client preferences. This flexibility is crucial for building APIs that can serve diverse clients with varying capabilities and requirements.

## What is Content Negotiation?

Content negotiation allows a single URL to serve multiple representations of the same resource. The client specifies its preferences through HTTP headers, and the server responds with the most appropriate representation or returns a 406 Not Acceptable status if it cannot satisfy the request.

### Basic Example
```http
# Client requests JSON
GET /api/users/123
Accept: application/json

Response: 200 OK
Content-Type: application/json
{
  "id": 123,
  "name": "John Doe",
  "email": "john@example.com"
}

# Client requests XML
GET /api/users/123
Accept: application/xml

Response: 200 OK
Content-Type: application/xml
<?xml version="1.0"?>
<user>
  <id>123</id>
  <name>John Doe</name>
  <email>john@example.com</email>
</user>

# Client requests unsupported format
GET /api/users/123
Accept: application/yaml

Response: 406 Not Acceptable
Content-Type: application/json
{
  "error": "not_acceptable",
  "message": "Requested format not available",
  "available_formats": ["application/json", "application/xml", "text/csv"]
}
```

## Types of Content Negotiation

### 1. Media Type Negotiation
Negotiating the format of the response content.

```http
# Multiple acceptable formats with quality values
GET /api/products
Accept: application/json,application/xml;q=0.8,text/csv;q=0.6,*/*;q=0.1

# Server chooses best available format
Response: 200 OK
Content-Type: application/json; charset=utf-8
{
  "products": [
    {"id": 1, "name": "Laptop", "price": 999.99},
    {"id": 2, "name": "Phone", "price": 599.99}
  ]
}

# CSV format request
GET /api/products
Accept: text/csv

Response: 200 OK
Content-Type: text/csv; charset=utf-8
Content-Disposition: attachment; filename="products.csv"

id,name,price
1,Laptop,999.99
2,Phone,599.99
```

### 2. Language Negotiation
Serving content in different languages.

```http
# Request English content
GET /api/articles/123
Accept-Language: en-US,en;q=0.9

Response: 200 OK
Content-Language: en-US
Content-Type: application/json

{
  "id": 123,
  "title": "Getting Started with REST APIs",
  "content": "REST APIs are a fundamental part of modern web development...",
  "author": "John Doe",
  "published_date": "2025-08-27"
}

# Request Spanish content
GET /api/articles/123
Accept-Language: es-ES,es;q=0.8,en;q=0.6

Response: 200 OK
Content-Language: es-ES
Content-Type: application/json

{
  "id": 123,
  "title": "Comenzando con APIs REST",
  "content": "Las APIs REST son una parte fundamental del desarrollo web moderno...",
  "author": "John Doe",
  "published_date": "2025-08-27"
}

# Language not available, fallback to default
GET /api/articles/123
Accept-Language: zh-CN

Response: 200 OK
Content-Language: en-US
Vary: Accept-Language
Content-Type: application/json

{
  "id": 123,
  "title": "Getting Started with REST APIs",
  "content": "REST APIs are a fundamental part of modern web development...",
  "warning": "Requested language not available, serving default English content"
}
```

### 3. Encoding Negotiation
Negotiating compression and encoding formats.

```http
# Request compressed response
GET /api/large-dataset
Accept-Encoding: gzip, deflate, br

Response: 200 OK
Content-Encoding: gzip
Content-Type: application/json
Content-Length: 1234
Vary: Accept-Encoding

# Compressed JSON response body

# Request without compression support
GET /api/large-dataset
Accept-Encoding: identity

Response: 200 OK
Content-Type: application/json
Content-Length: 5678

# Uncompressed JSON response body
```

### 4. Character Set Negotiation
Specifying preferred character encodings.

```http
# Request UTF-8 encoding
GET /api/international-data
Accept-Charset: utf-8,iso-8859-1;q=0.5

Response: 200 OK
Content-Type: application/json; charset=utf-8

{
  "message": "Hello 世界 🌍",
  "names": ["José", "François", "Müller", "王小明"]
}

# Request specific character set
GET /api/data
Accept-Charset: iso-8859-1

Response: 200 OK
Content-Type: application/json; charset=iso-8859-1

{
  "message": "Hello World",
  "note": "Special characters converted to compatible format"
}
```

## Quality Values (q-values)

Quality values indicate the relative preference for different options, ranging from 0.0 to 1.0.

```http
# Preference order: JSON (highest), XML (medium), CSV (low), anything else (lowest)
GET /api/data
Accept: application/json;q=1.0,application/xml;q=0.8,text/csv;q=0.6,*/*;q=0.1

# Language preferences: US English (highest), general English (medium), Spanish (low)
GET /api/content
Accept-Language: en-US;q=1.0,en;q=0.8,es;q=0.5

# Encoding preferences: brotli (highest), gzip (medium), deflate (low)
GET /api/files
Accept-Encoding: br;q=1.0,gzip;q=0.8,deflate;q=0.6

# Complex negotiation example
GET /api/products
Accept: application/json;q=0.9,application/xml;q=0.8,text/html;q=0.7
Accept-Language: en-US;q=1.0,en;q=0.8,fr;q=0.6
Accept-Encoding: gzip;q=1.0,deflate;q=0.8
Accept-Charset: utf-8;q=1.0,iso-8859-1;q=0.8

Response: 200 OK
Content-Type: application/json; charset=utf-8
Content-Language: en-US
Content-Encoding: gzip
Vary: Accept, Accept-Language, Accept-Encoding, Accept-Charset
```

## Server-Driven vs Agent-Driven Negotiation

### Server-Driven Negotiation
Server automatically selects the best representation based on request headers.

```http
# Client sends preferences
GET /api/users/123
Accept: application/json,application/xml;q=0.8
Accept-Language: en-US,es;q=0.6

# Server chooses and responds
Response: 200 OK
Content-Type: application/json; charset=utf-8
Content-Language: en-US
Vary: Accept, Accept-Language

{
  "id": 123,
  "name": "John Doe",
  "email": "john@example.com"
}
```

### Agent-Driven Negotiation
Server provides a list of available representations, client chooses.

```http
# Initial request
GET /api/users/123
Accept: */*

# Server responds with options
Response: 300 Multiple Choices
Content-Type: application/json

{
  "message": "Multiple representations available",
  "alternatives": [
    {
      "href": "/api/users/123",
      "type": "application/json",
      "language": "en-US",
      "title": "User data in JSON format"
    },
    {
      "href": "/api/users/123",
      "type": "application/xml", 
      "language": "en-US",
      "title": "User data in XML format"
    },
    {
      "href": "/api/users/123",
      "type": "application/json",
      "language": "es-ES",
      "title": "Datos del usuario en formato JSON"
    }
  ]
}

# Client makes specific choice
GET /api/users/123
Accept: application/xml
Accept-Language: en-US

Response: 200 OK
Content-Type: application/xml; charset=utf-8
Content-Language: en-US
```

## API Versioning Through Content Negotiation

### Version in Accept Header
```http
# Request specific API version
GET /api/users/123
Accept: application/vnd.myapi.v1+json

Response: 200 OK
Content-Type: application/vnd.myapi.v1+json

{
  "id": 123,
  "name": "John Doe",
  "email": "john@example.com"
}

# Request newer API version
GET /api/users/123
Accept: application/vnd.myapi.v2+json

Response: 200 OK
Content-Type: application/vnd.myapi.v2+json

{
  "id": 123,
  "full_name": "John Doe",
  "email_address": "john@example.com",
  "profile": {
    "created_at": "2025-01-15T10:30:00Z",
    "last_login": "2025-08-27T09:15:00Z"
  }
}

# Version not supported
GET /api/users/123
Accept: application/vnd.myapi.v5+json

Response: 406 Not Acceptable
{
  "error": "version_not_supported",
  "message": "API version 5 is not supported",
  "supported_versions": ["v1", "v2", "v3"],
  "latest_version": "v3"
}
```

### Vendor-Specific Media Types
```http
# GitHub API style versioning
GET /api/repositories/123
Accept: application/vnd.github.v3+json

Response: 200 OK
Content-Type: application/vnd.github.v3+json

# Stripe API style
GET /api/charges/123
Accept: application/vnd.stripe.v2020-08-27+json

Response: 200 OK
Content-Type: application/vnd.stripe.v2020-08-27+json
```

## Implementing Content Negotiation

### Server Implementation Example
```python
# Python Flask example
from flask import Flask, request, jsonify, make_response
import json
import xml.etree.ElementTree as ET

app = Flask(__name__)

@app.route('/api/users/<int:user_id>')
def get_user(user_id):
    user_data = {
        "id": user_id,
        "name": "John Doe",
        "email": "john@example.com"
    }
    
    # Parse Accept header
    accept_header = request.headers.get('Accept', 'application/json')
    
    if 'application/json' in accept_header:
        response = make_response(jsonify(user_data))
        response.headers['Content-Type'] = 'application/json'
        return response
    
    elif 'application/xml' in accept_header:
        # Convert to XML
        root = ET.Element('user')
        for key, value in user_data.items():
            elem = ET.SubElement(root, key)
            elem.text = str(value)
        
        xml_string = ET.tostring(root, encoding='unicode')
        response = make_response(xml_string)
        response.headers['Content-Type'] = 'application/xml'
        return response
    
    elif 'text/csv' in accept_header:
        # Convert to CSV
        csv_data = "id,name,email\n"
        csv_data += f"{user_data['id']},{user_data['name']},{user_data['email']}"
        
        response = make_response(csv_data)
        response.headers['Content-Type'] = 'text/csv'
        response.headers['Content-Disposition'] = 'attachment; filename="user.csv"'
        return response
    
    else:
        # Not acceptable
        error_response = {
            "error": "not_acceptable",
            "message": "Requested format not available",
            "available_formats": ["application/json", "application/xml", "text/csv"]
        }
        response = make_response(jsonify(error_response), 406)
        return response

# Add Vary header for caching
@app.after_request
def after_request(response):
    response.headers['Vary'] = 'Accept, Accept-Language, Accept-Encoding'
    return response
```

### Client Implementation Example
```javascript
// JavaScript client with content negotiation
class ApiClient {
  constructor(baseUrl) {
    this.baseUrl = baseUrl;
    this.defaultHeaders = {
      'Accept': 'application/json',
      'Accept-Language': 'en-US,en;q=0.9',
      'Accept-Encoding': 'gzip, deflate, br'
    };
  }

  async request(url, options = {}) {
    const headers = {
      ...this.defaultHeaders,
      ...options.headers
    };

    const response = await fetch(`${this.baseUrl}${url}`, {
      ...options,
      headers
    });

    if (response.status === 406) {
      const errorData = await response.json();
      throw new Error(`Content negotiation failed: ${errorData.message}`);
    }

    return this.parseResponse(response);
  }

  async parseResponse(response) {
    const contentType = response.headers.get('Content-Type');
    
    if (contentType.includes('application/json')) {
      return await response.json();
    } else if (contentType.includes('application/xml')) {
      const text = await response.text();
      // Parse XML (using DOMParser or xml2js library)
      const parser = new DOMParser();
      return parser.parseFromString(text, 'application/xml');
    } else if (contentType.includes('text/csv')) {
      return await response.text();
    } else {
      return await response.text();
    }
  }

  // Get user data in different formats
  async getUserAsJson(userId) {
    return this.request(`/api/users/${userId}`, {
      headers: { 'Accept': 'application/json' }
    });
  }

  async getUserAsXml(userId) {
    return this.request(`/api/users/${userId}`, {
      headers: { 'Accept': 'application/xml' }
    });
  }

  async getUserAsCsv(userId) {
    return this.request(`/api/users/${userId}`, {
      headers: { 'Accept': 'text/csv' }
    });
  }

  // API versioning through Accept header
  async getUserV2(userId) {
    return this.request(`/api/users/${userId}`, {
      headers: { 'Accept': 'application/vnd.myapi.v2+json' }
    });
  }
}
```

## Caching and Content Negotiation

### Vary Header
The Vary header tells caches which request headers affect the response content.

```http
# Request with specific preferences
GET /api/users/123
Accept: application/json
Accept-Language: en-US
Accept-Encoding: gzip

Response: 200 OK
Content-Type: application/json; charset=utf-8
Content-Language: en-US
Content-Encoding: gzip
Vary: Accept, Accept-Language, Accept-Encoding
Cache-Control: public, max-age=3600

# Different request with different preferences
GET /api/users/123
Accept: application/xml
Accept-Language: es-ES
Accept-Encoding: deflate

Response: 200 OK
Content-Type: application/xml; charset=utf-8
Content-Language: es-ES
Content-Encoding: deflate
Vary: Accept, Accept-Language, Accept-Encoding
Cache-Control: public, max-age=3600

# Cache will store separate copies for different Accept combinations
```

### ETags with Content Negotiation
```http
# First request
GET /api/users/123
Accept: application/json
Accept-Language: en-US

Response: 200 OK
Content-Type: application/json; charset=utf-8
Content-Language: en-US
ETag: "user-123-json-en-v1"
Vary: Accept, Accept-Language

# Conditional request
GET /api/users/123
Accept: application/json
Accept-Language: en-US
If-None-Match: "user-123-json-en-v1"

Response: 304 Not Modified
ETag: "user-123-json-en-v1"
Vary: Accept, Accept-Language

# Different format request
GET /api/users/123
Accept: application/xml
Accept-Language: en-US
If-None-Match: "user-123-json-en-v1"

Response: 200 OK
Content-Type: application/xml; charset=utf-8
Content-Language: en-US
ETag: "user-123-xml-en-v1"
Vary: Accept, Accept-Language
```

## Content Negotiation Best Practices

### 1. Provide Sensible Defaults
```http
# Client doesn't specify preferences
GET /api/users/123

# Server uses sensible defaults
Response: 200 OK
Content-Type: application/json; charset=utf-8
Content-Language: en-US
Vary: Accept, Accept-Language

{
  "id": 123,
  "name": "John Doe",
  "email": "john@example.com"
}
```

### 2. Support Standard Media Types
```http
# Support widely-used formats
GET /api/data
Accept: application/json     # Primary format
Accept: application/xml      # Alternative format
Accept: text/csv            # Export format
Accept: application/pdf     # Report format
Accept: text/html           # Browser-friendly format
```

### 3. Clear Error Messages
```http
# Helpful error response
GET /api/users/123
Accept: application/yaml

Response: 406 Not Acceptable
Content-Type: application/json

{
  "error": "not_acceptable",
  "message": "The requested format 'application/yaml' is not supported for this resource",
  "requested_format": "application/yaml",
  "available_formats": [
    {
      "format": "application/json",
      "description": "JSON representation"
    },
    {
      "format": "application/xml", 
      "description": "XML representation"
    },
    {
      "format": "text/csv",
      "description": "CSV export format"
    }
  ],
  "documentation": "https://api.example.com/docs/content-negotiation"
}
```

### 4. Performance Considerations
```http
# Optimize for common cases
GET /api/users
Accept: application/json    # Fast path - pre-serialized
Accept: application/xml     # Transform from JSON
Accept: text/csv           # Generate on-demand for exports

# Use caching effectively
Response: 200 OK
Content-Type: application/json
Cache-Control: public, max-age=3600, stale-while-revalidate=86400
Vary: Accept, Accept-Language
```

## Common Pitfalls

### 1. Ignoring Accept Header
```http
# Bad - Always return JSON regardless of Accept header
GET /api/users/123
Accept: application/xml

Response: 200 OK
Content-Type: application/json
# Returns JSON even though XML was requested

# Good - Honor Accept header or return 406
Response: 406 Not Acceptable
# Or transform to XML as requested
```

### 2. Incomplete Vary Header
```http
# Bad - Missing Vary header
GET /api/users/123
Accept: application/json
Accept-Language: en-US

Response: 200 OK
Content-Type: application/json; charset=utf-8
Content-Language: en-US
# Missing: Vary: Accept, Accept-Language

# Good - Include Vary header for caching
Response: 200 OK
Content-Type: application/json; charset=utf-8
Content-Language: en-US
Vary: Accept, Accept-Language
```

### 3. Poor Quality Value Handling
```http
# Bad - Not respecting q-values
GET /api/data
Accept: application/xml;q=0.1,application/json;q=0.9

Response: 200 OK
Content-Type: application/xml
# Should prefer JSON (higher q-value)

# Good - Respect quality preferences
Response: 200 OK
Content-Type: application/json
```

## 🎯 Interview Questions & Answers

### Q: What is content negotiation, and why is it important?
**Answer:** Content negotiation is the HTTP mechanism for choosing among several representations of the same resource, such as JSON or XML, English or Spanish, gzip or Brotli. In proactive (server-driven) negotiation, the client states its preferences in `Accept`, `Accept-Language` and `Accept-Encoding`, and the server picks the best match and labels it with `Content-Type`, `Content-Language` and `Content-Encoding`. It lets one URL serve different clients without separate endpoints, supports localization and compression, and keeps a resource's identity separate from its format. The server must also send `Vary` so caches keep the variants apart.

### Q: How do quality values (q-values) work in content negotiation?
**Answer:** A q-value is a weight from 0 to 1, with up to three decimal places, that ranks how much the client wants each option; when it is omitted, it is 1. In `Accept: application/json, application/xml;q=0.8, */*;q=0.1`, JSON is preferred, XML comes next, and anything else is a last resort. `q=0` means "not acceptable", so `Accept-Encoding: gzip, identity;q=0` refuses uncompressed responses. When several ranges match a type, the most specific one sets its weight: with `text/*;q=0.3, text/html`, HTML gets 1 and other text types get 0.3. The server serves the highest-weighted option it supports.

### Q: What is the purpose of the Vary header in content negotiation?
**Answer:** `Vary` tells caches which request headers were used to select the response, so they store and reuse a separate variant for each combination of values. If a response carries `Vary: Accept, Accept-Language`, a cache may reuse it only for requests whose `Accept` and `Accept-Language` match the original request. Without `Vary`, a CDN could serve a cached XML or Spanish response to a client that asked for JSON or English. Keep the list short and normalize header values where possible, because each listed header multiplies cache entries; `Vary: *` means a cache can never reuse the response.

### Q: How can content negotiation be used for API versioning?
**Answer:** Put the version in a vendor media type that the client requests with `Accept`, for example `Accept: application/vnd.myapi.v2+json`. The server returns that type in `Content-Type`, adds `Vary: Accept` for caches, and returns `406 Not Acceptable` if the version is not supported. This treats a version as another representation of the same resource, so the URL stays stable, which many consider closer to REST. The costs are that versions are less visible in logs and browsers, harder to test with simple tools and harder to route in some gateways, which is why path versioning remains more common.

### Q: What should happen when a server can't satisfy a content negotiation request?
**Answer:** RFC 9110 lets the server either send `406 Not Acceptable` or ignore the preference and return a default representation. A strict API usually returns `406` with a body listing the supported media types, which makes the mismatch obvious; a lenient one returns its default, such as JSON, with the real `Content-Type`, so the client can detect what it got. For an unsupported language, falling back to a default language with the correct `Content-Language` is normal. A request body in a format the server does not accept is a different case and gets `415 Unsupported Media Type`.

### Q: How does content negotiation affect caching strategies?
**Answer:** Every negotiated header multiplies the number of cached variants, so responses must declare those headers in `Vary` and caches must include them in the key. A response that varies on `Accept`, `Accept-Language` and `Accept-Encoding` can be stored once per combination of values, and raw values vary widely between clients. Normalize headers at the CDN into a few buckets, such as the languages you support, vary only on headers that really change the output, and give each variant its own `ETag`, since a strong ETag should be unique across a resource's representations. For heavily cached content, putting the language or format in the URL avoids `Vary` altogether.

### Q: What is the difference between server-driven and agent-driven negotiation?
**Answer:** In server-driven (proactive) negotiation, the server chooses the representation from the request's `Accept` headers in a single round trip; in agent-driven (reactive) negotiation, the server lists the available representations and the client picks one. Proactive negotiation is fast and almost universal, but the server must decide from limited information and needs `Vary` for caching. Reactive negotiation lets the client decide with full information, typically after a `300 Multiple Choices` response that lists alternative URIs, but it costs an extra request and HTTP defines no standard format for the list, so APIs rarely use it.

### Q: How do you implement language negotiation in REST APIs?
**Answer:** Read `Accept-Language`, match its language tags against the locales you support, and return the best one with `Content-Language` and `Vary: Accept-Language` in the response. Use a standard matching algorithm such as RFC 4647 lookup, so `en-GB` falls back to `en` when there is no British English, and honor q-values. When nothing matches, serve a documented default language rather than `406`. Let users override the header with an explicit choice, such as a `lang` parameter or a profile setting, because the header reflects device settings. Translate only human-readable text, and keep codes, enums, numbers and dates in machine-readable formats.

### Q: What are the performance implications of content negotiation?
**Answer:** Choosing a representation is cheap; the costs come from producing several formats and from storing more cache variants. Each extra format adds serialization work and test surface, compression costs CPU on every response unless the result is cached or precompressed, and every header in `Vary` splits the cache and lowers hit rates. Keep the set of supported formats small, use JSON as the fast default, cache serialized or compressed variants, and precompress static content with Brotli or gzip. Compression usually pays off for large text responses but not for tiny payloads or already-compressed content such as images.

### Q: How should mobile vs desktop clients handle content negotiation differently?
**Answer:** Mobile and desktop clients should state what they need through standard headers and explicit parameters, rather than the server guessing from `User-Agent`. Mobile clients should always send `Accept-Encoding` for compression, request smaller payloads through field selection or a lighter representation, ask for image sizes and formats that suit the screen, and can send the `Save-Data` client hint on constrained networks. Desktop clients can request fuller representations. Varying responses on `User-Agent` is brittle and ruins cache hit rates because it has so many distinct values; if you must split by device class, map it to a small set of values first.
