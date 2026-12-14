# Async Operations (202 Pattern)

Use asynchronous processing for long-running tasks. Return 202 Accepted with a job resource.

## Pattern

```http
POST /api/reports
{
  "type": "sales",
  "range": "2025-01-01:2025-08-27"
}

202 Accepted
Location: /api/jobs/job_abc
{
  "job_id": "job_abc",
  "status": "queued",
  "status_url": "/api/jobs/job_abc",
  "estimated_completion": "2025-08-27T10:45:00Z"
}

# Poll job status
GET /api/jobs/job_abc
200 OK
{
  "job_id": "job_abc",
  "status": "processing",
  "progress": 45
}

# When complete
GET /api/jobs/job_abc
200 OK
{
  "job_id": "job_abc",
  "status": "succeeded",
  "result_url": "/api/reports/rep_123"
}
```

## Features

- Webhooks or SSE for push notifications
- Retry and dead-letter queues
- Idempotent job submission

## 🎯 Interview Questions & Answers

### Q: When should you choose the asynchronous 202 pattern?
**Answer:** Use the async pattern when an operation takes longer than a client should wait on one HTTP request, often more than a few seconds, or might outlast gateway and load-balancer timeouts. Typical cases are report generation, media processing, bulk imports and exports, and workflows that call slow third parties. The server returns `202 Accepted` right away with a job resource and status URL, background workers do the work, and the client polls or receives a webhook. Keep fast operations synchronous, because the async pattern adds job storage, workers, status endpoints and extra client logic.

### Q: How do you track and resume asynchronous jobs?
**Answer:** Model each job as a persistent resource with a stable ID, a status state machine and timestamps, stored in a durable database or queue rather than in worker memory. Record states such as `queued`, `processing`, `succeeded`, `failed` and `cancelled`, plus progress, attempt count and the result or error, and expose them at `GET /jobs/{id}`. Clients that lose the job ID can list their jobs (`GET /jobs?status=processing`) or resubmit with the same `Idempotency-Key` to get the existing job back. Workers checkpoint progress on long jobs so a restarted job resumes from the last checkpoint, and heartbeats or leases detect stuck workers.

### Q: How do you secure job status endpoints?
**Answer:** Treat jobs like any other protected resource: authenticate every request and check that the caller owns the job or belongs to its tenant. Random, unguessable job IDs such as UUIDs add defense in depth, but never replace authorization, because leaked or predictable IDs otherwise lead to broken object-level authorization (BOLA). Returning `404` instead of `403` for other users' jobs avoids revealing that they exist. Serve results through short-lived signed URLs, keep internal details such as stack traces out of job error messages, and rate-limit polling so clients can't overload the endpoint.

### Q: How do you handle failures and retries in asynchronous jobs?
**Answer:** Classify failures first: retry transient ones such as timeouts, `503` responses or lock conflicts automatically with exponential backoff and jitter up to a maximum attempt count, and fail fast on permanent ones such as invalid input. Queues usually deliver at least once, so job steps must be idempotent or deduplicated to avoid repeating side effects. After the last attempt, move the job to a dead-letter queue, set its status to `failed` with a clear error code and message, and notify the client by webhook if it subscribed. Offer a retry operation such as `POST /jobs/{id}/retry`, and alert operators when dead-letter queues grow.

### Q: How do you estimate and report job progress?
**Answer:** Base progress on measurable units of work: items processed out of the total, bytes read out of the file size, or completed steps out of a known number of steps. Report it as a `progress` percentage or as `completed` and `total` counts, updated periodically rather than on every item. When the total is unknown, report stage names such as `validating` or `processing`, or counts without a percentage, rather than inventing one. An `estimated_completion` time can be extrapolated from throughput so far, but label it an estimate and keep percentages from going backwards. Some APIs also send `Retry-After` on status responses to suggest a polling interval.
