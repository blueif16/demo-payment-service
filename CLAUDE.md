# SRE Auto-Fix Instruction

## Incident
ID: inc_20260221_022258_25ieqr
Severity: P3
Service: payment-service

## Root Cause
In src/payment/processor.py, the process_payment() function at line 28 performs `customer_id = order['customer']['id']` without checking if order['customer'] is None. When a guest checkout request arrives with order['customer'] set to None, Python raises TypeError: 'NoneType' object is not subscriptable, which the /charge route in app.py catches but returns as a 500 error. The bug was introduced in the initial commit df1d79d0 and remains unpatched on main — none of the 8+ fix PRs from prior incidents have been merged.

## Fix to Apply
In src/payment/processor.py, in the process_payment() function, replace `customer_id = order['customer']['id']` with a null-safe guard: (1) `customer = order.get('customer')`, (2) `if customer is None: raise ValueError('order.customer is required for payment processing')`, (3) `customer_id = customer['id']`. This converts the unhandled TypeError (500 response) into a descriptive ValueError that the /charge route handler in app.py already catches and returns as a 400 response. CRITICAL: one of the existing fix PRs (e.g., #7 or #8) must actually be merged to main to stop this recurring incident.

## Target File
src/payment/processor.py

## Evidence / Reasoning
Evidence chain: (1) The alert fired on payment-service with error spike then recovered. (2) The file src/payment/processor.py on main (verified via get_file_contents) still contains the unsafe access `customer_id = order['customer']['id']` at line 28 with no null guard. (3) app.py confirms the /charge route catches TypeError and returns 500, while ValueError would return 400. (4) The only commit in the last 24h is the initial commit df1d79d0 — no fix PRs have been merged. (5) Five past incidents (inc_20260221_020858_sz36bx being an exact match) all confirm the identical root cause with 0.95-0.97 confidence. (6) The alert status is [Recovered], indicating transient guest checkout traffic triggered the error spike. Severity assessed as P3: this affects only guest checkout requests (subset of users), the service recovers on its own, and no data loss occurs — the payment simply fails with a 500 instead of a proper 400 validation error.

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
