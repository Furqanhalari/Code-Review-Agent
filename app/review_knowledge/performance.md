# Performance Review Guide

## Algorithmic Efficiency
- Watch for O(n²) loops over large collections.
- Prefer set/dict lookups over repeated linear scans.
- Avoid unnecessary copies of large data structures.

## Database and I/O
- Use batch queries instead of N+1 query patterns.
- Add indexes for frequently filtered columns.
- Close connections and file handles promptly.

## Caching
- Cache expensive computations when inputs are stable.
- Set TTLs on caches to avoid stale data.
- Do not cache sensitive per-user data in shared stores.

## API and Network
- Paginate large result sets.
- Compress large payloads when appropriate.
- Use timeouts on external HTTP calls.

## Python-Specific
- Use generators for large sequences instead of building huge lists.
- Profile before micro-optimizing.
- Avoid blocking the event loop in async code.
