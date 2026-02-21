# SRE Auto-Fix Instruction

## Incident
ID: inc_20260221_021758_3flk4k
Severity: P3
Service: payment-service

## Root Cause
In src/payment/processor.py, the process_payment() function at line 28 performs `customer_id = order['customer']['id']` without checking if order['customer'] is None. When a guest checkout request arrives with order['customer'] set to None, Python raises TypeError: 'NoneType' object is not subscriptable, resulting in a 500 error from the /charge route. The bug was introduced in commit df1d79d0 and remains unpatched on main despite multiple prior incidents and fix PRs (PRs #1, #2, #3, #4, #6, #7 — none merged).

## Fix to Apply
In src/payment/processor.py, in the process_payment() function, replace `customer_id = order['customer']['id']` with a null-safe guard: (1) `customer = order.get('customer')`, (2) `if customer is None: raise ValueError('order.customer is required for payment processing')`, (3) `customer_id = customer['id']`. This converts the unhandled TypeError (500 response) into a descriptive ValueError that the /charge route handler in app.py already catches and returns as a 400 response. Critically, one of the existing fix PRs must actually be merged to main.

## Target File
src/payment/processor.py

## Evidence / Reasoning
Evidence chain: (1) The alert shows sre.app.errors > 2.0 for payment-service over the last 5 minutes. (2) The only commit in the last 24h is df1d79d0 (initial commit) which introduced the bug. (3) The current source on main at src/payment/processor.py line 28 shows `customer_id = order['customer']['id']` with no null guard — confirmed via get_file_contents. (4) The /charge route in app.py catches TypeError and returns a 500, but does not prevent the error from being counted by Datadog. (5) There are 5+ identical past incidents (exact match on error signature and service) all identifying the same root cause with 0.97 confidence. (6) Despite multiple fix PRs being opened (#1-#7), none have been merged — the deploy history shows only the initial commit on main. (7) Severity assessed as P3: guest checkout is a subset of payment traffic, the service remains available for authenticated users with valid customer objects, and no data loss occurs — the request simply fails with a 500. While this touches payment flow (which could warrant P1/P2), the blast radius is limited to guest checkout requests with null customer fields, and there's no evidence of widespread payment processing failure.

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
