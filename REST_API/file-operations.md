# File Upload/Download

Handle files efficiently and securely in REST APIs.

## Upload

- Use multipart/form-data for browser uploads
- For large files, use pre-signed URLs (S3/GCS) and direct-to-storage

```http
POST /api/files
Content-Type: multipart/form-data

--boundary
Content-Disposition: form-data; name="file"; filename="report.pdf"
Content-Type: application/pdf

<binary data>
--boundary--

201 Created
Location: /api/files/file_123
{
  "id": "file_123",
  "name": "report.pdf",
  "size": 234567,
  "content_type": "application/pdf"
}
```

## Download

- Use Content-Disposition for filename
- Support range requests (206 Partial Content) for large files
- Set Cache-Control and integrity headers

```http
GET /api/files/file_123/download

200 OK
Content-Type: application/pdf
Content-Disposition: attachment; filename="report.pdf"
Content-Length: 234567
```

## Integrity and Security

- Virus scan, content-type verification
- Size limits and quotas
- Signed URLs with expiry

## 🎯 Interview Questions & Answers

### Q: What are the trade-offs between multipart uploads through the API and direct-to-storage uploads?
**Answer:** Multipart uploads through your API are simple and give the server full control, but every byte passes through your servers; direct-to-storage uploads with pre-signed URLs scale better but split the flow into several steps. With multipart, you can authorize, validate and scan in one request, which suits small files, but large uploads tie up app servers, bandwidth and request timeouts. With direct-to-storage, the API issues a short-lived signed URL, the client uploads to S3 or GCS, then confirms or a storage event notifies the API. This offloads traffic and enables resumable uploads, but validation and virus scanning happen afterwards, and abandoned uploads need cleanup.

### Q: How do you resume interrupted downloads and uploads?
**Answer:** For downloads, use HTTP range requests: the server advertises `Accept-Ranges: bytes`, the client asks for the missing part with `Range: bytes=1048576-`, and the server answers `206 Partial Content` with `Content-Range`. Sending `If-Range` with the strong `ETag` makes the server return the whole file instead if it has changed. For uploads, split the file into chunks and track which ones the server has received: S3 multipart uploads, Google Cloud Storage resumable uploads and the tus protocol let the client ask for the current offset and continue from there. Verify the final file with a checksum, and expire incomplete uploads after a set time.

### Q: How do you secure file access per user or role?
**Answer:** Keep storage buckets private and authorize every file request in your API, checking that the caller owns the file or has a role or share that grants access. After the check, either stream the file through the API or redirect to a short-lived pre-signed URL scoped to that one object, so the link stops working once it expires. Use unguessable file IDs without relying on them alone, store files under server-generated keys rather than user-supplied names, and serve user uploads with `Content-Disposition: attachment` and `X-Content-Type-Options: nosniff`, ideally from a separate domain, to prevent stored XSS. Log access to sensitive files.

### Q: How do you serve large files efficiently, for example with CDNs and range requests?
**Answer:** Serve large files from object storage through a CDN rather than through application servers, and support range requests. The CDN caches files at edge locations near users and offloads the origin; for private files, use signed URLs or signed cookies with short expiry. Range support (`Accept-Ranges: bytes` and `206 Partial Content`) enables resumable and parallel downloads and seeking in media. Use versioned or content-hashed URLs with a long `max-age` so files can be cached aggressively, send `ETag` and `Content-Length`, and compress only compressible formats, since images, video and archives are already compressed. Stream files instead of loading them fully into memory.

### Q: What are best practices for file metadata and lifecycle management?
**Answer:** Store file metadata in your database and the bytes in object storage, linked by a server-generated storage key. Typical metadata includes owner, original filename, detected content type, size, checksum such as SHA-256, upload and scan status, retention class and timestamps, so you can list, search and authorize files without touching storage. Track a state machine such as `pending`, `uploaded`, `scanned`, `available` and `deleted`, and clean up abandoned or orphaned uploads. Use storage lifecycle rules to move old files to cheaper tiers and delete them after their retention period, and make sure deletion requests also remove derived copies such as thumbnails.
