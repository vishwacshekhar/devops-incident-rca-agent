SRE_RUNBOOK = """
# INTERNAL SRE INCIDENT RUNBOOK (v4.2)

## INC-101: PostgreSQL Connection Pool Exhaustion
- **Symptoms:** `FATAL: remaining connection slots are reserved`, `TimeoutError: QueuePool limit of size 20 overflow 10 reached`.
- **Root Cause:** Unclosed database sessions in payment microservice or sudden traffic spike without PgBouncer pooling.
- **Standard Remediation:**
  1. Restart `payment-worker` pods safely to flush hung idle transactions.
  2. Increase `max_connections` or route traffic through `PgBouncer` transaction pooling.
  3. Patch `checkout_service.py` to wrap DB sessions inside `with SessionLocal() as db:` context managers.

## INC-102: Redis Cache Eviction & Upstream API Rate Limit (429)
- **Symptoms:** `OOM command not allowed when used memory > 'maxmemory'`, followed by `HTTP 429 Too Many Requests` on `/api/v2/catalog`.
- **Root Cause:** Cache keys missing TTL (Time-To-Live), causing Redis memory saturation and cascading fallback load onto upstream partner APIs.
- **Standard Remediation:**
  1. Flush non-volatile cache keys (`redis-cli FLUSHDB ASYNC`) and enforce `maxmemory-policy allkeys-lru`.
  2. Set `EX=300` TTL on all catalog cache writes in `catalog_cache.py`.

## INC-103: Disk Space Saturation on Log Volume (/var/log)
- **Symptoms:** `OSError: [Errno 28] No space left on device`, container healthcheck failures on `order-processor`.
- **Root Cause:** Debug logging left enabled in production without logrotate compression.
- **Standard Remediation:**
  1. Truncate oversized `.log` files older than 24 hours (`find /var/log -name "*.log" -mtime +1 -delete`).
  2. Switch `LOG_LEVEL=INFO` in production environment config and enable daily `logrotate`.
"""

SAMPLE_LOGS = {
    "Scenario 1: 3:00 AM Payment Gateway Crash (DB Pool Exhaustion)": """2026-12-07 02:58:11 INFO  [api-gateway] GET /health 200 OK (12ms)
2026-12-07 02:59:02 INFO  [auth-service] Token validated for user_id=88412
2026-12-07 03:00:14 WARN  [payment-service] DB connection checkout latency elevated: 4120ms
2026-12-07 03:00:45 WARN  [payment-service] Active connections: 30/30 (overflow limit reached)
2026-12-07 03:01:03 ERROR [payment-service] sqlalchemy.exc.TimeoutError: QueuePool limit of size 20 overflow 10 reached, connection timed out, timeout 30.00
2026-12-07 03:01:05 ERROR [postgres-primary] FATAL: remaining connection slots are reserved for non-replication superuser connections
2026-12-07 03:01:12 CRITICAL [checkout-api] POST /api/v1/pay failed with HTTP 503 Service Unavailable (File: checkout_service.py, line 142)
2026-12-07 03:01:30 ERROR [payment-service] Transaction rollback failed: connection already closed""",

    "Scenario 2: Flash Sale Catalog Outage (Redis OOM + 429 Spike)": """2026-12-07 11:10:01 INFO  [catalog-service] Flash sale traffic surge: 14,200 req/min
2026-12-07 11:11:19 WARN  [redis-cache] Used memory at 98.4% (3.94GB / 4.00GB)
2026-12-07 11:11:44 ERROR [redis-cache] redis.exceptions.ResponseError: OOM command not allowed when used memory > 'maxmemory'
2026-12-07 11:11:46 WARN  [catalog-service] Cache write failed in catalog_cache.py:88, falling back to live upstream vendor API
2026-12-07 11:12:03 ERROR [upstream-client] HTTP 429 Too Many Requests from vendor-inventory-api (Retry-After: 60s)
2026-12-07 11:12:15 CRITICAL [catalog-service] Circuit breaker OPEN for /api/v2/catalog - 64% requests failing""",

    "Scenario 3: Order Container Crash (Disk Full)": """2026-12-07 04:15:00 INFO  [order-processor] Processing batch #9921 (450 orders)
2026-12-07 04:16:12 WARN  [node-exporter] Disk usage on /var/log reached 99.8% (49.9GB / 50.0GB)
2026-12-07 04:16:40 ERROR [order-processor] OSError: [Errno 28] No space left on device while writing /var/log/orders_debug.log
2026-12-07 04:16:45 CRITICAL [k8s-kubelet] Liveness probe failed for pod order-processor-7d9f8b: container unhealthy, restarting"""
}
