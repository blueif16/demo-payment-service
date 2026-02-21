# SRE Auto-Fix Instruction

## Incident
ID: inc_20260221_012223_6sohn2
Severity: P2
Service: payment-service

## Root Cause
Cross-service cascade failure. The origin service is inventory-service (src/inventory/checker.py), where a urllib3.HTTPConnectionPool is configured with maxsize=1 (line 18). Under any concurrent load (2+ simultaneous requests), the pool blocks and times out after 1 second, raising a ConnectionError that surfaces as a 503 response to callers. The victim service is payment-service (src/payment/processor.py), where process_order() calls inventory-service's /check-stock endpoint and uses resp.raise_for_status() (line 53) without any error handling, causing an unhandled requests.exceptions.HTTPError: 503 to crash the order flow.

## Fix to Apply
Two changes are needed: (1) In src/inventory/checker.py, increase the connection pool maxsize from 1 to 10 and increase timeout from 1.0 to 2.0: change `_pool = urllib3.HTTPConnectionPool('warehouse-db', maxsize=1, block=True, timeout=1.0)` to `_pool = urllib3.HTTPConnectionPool('warehouse-db', maxsize=10, block=True, timeout=2.0)`. Also fix get_live_inventory() to return -1 as a safe fallback instead of raising ConnectionError. (2) In src/payment/processor.py, wrap the inventory service call in process_order() with a try/except for requests.exceptions.RequestException, returning a graceful error response {'status': 'error', 'reason': 'Inventory service unavailable'} instead of crashing.

## Target File
src/inventory/checker.py

## Evidence / Reasoning
Evidence chain: (1) The alert reports HTTPError: 503 from inventory-service during process_order in payment-service. (2) Examining src/payment/processor.py: process_order() calls http://inventory-service:5002/check-stock and calls resp.raise_for_status() with no error handling — this is the crash site but not the root cause. (3) Examining src/inventory/checker.py: the module-level _pool is configured with maxsize=1 and timeout=1.0 second. Under concurrent load, get_live_inventory() blocks on the pool and raises ConnectionError, which the Flask app converts to a 503 response. (4) A past incident (inc_20260125_140500_def) confirms the exact same pattern — inventory-service returning 503 due to connection pool maxsize=1 in src/inventory/checker.py, with the same fix of increasing maxsize to 10. (5) The origin of the failure is inventory-service's undersized connection pool; payment-service is the victim. Both services need fixes but the root cause is the connection pool configuration. (6) Severity confirmed as P2: the /order endpoint (full payment flow) is broken under any concurrent load, blocking revenue, but no data loss occurs.

## Test Command
python -m pytest tests/ -x --tb=short --json-report --json-report-file=/tmp/test-report.json

## Constraints
- Make the minimal change necessary to fix the root cause
- Do not modify any other files unless absolutely required by the fix
- Do not refactor, rename, or restructure anything beyond the fix
- Preserve existing code style, imports, and function signatures
- After making the edit, run the test command above to verify
- If tests fail, read the error output carefully and adjust your fix
- Do NOT remove or modify existing comments unless they describe the buggy behavior

## AI Validation (TestSprite)
- ONLY after local tests pass, invoke the TestSprite MCP tool
- Instruct TestSprite to analyze the target file and generate edge-case unit tests
- Restrict to static analysis and local unit testing — no network/endpoint testing
- If TestSprite tests expose a flaw, adjust your fix and re-run local tests
- Maximum 2 rounds of TestSprite validation — if still failing, proceed with local-passing fix
- If a TestSprite-generated test is unreasonable (testing unrelated logic), skip it and note why
