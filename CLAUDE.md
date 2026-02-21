# SRE Auto-Fix Instruction

## Incident
ID: inc_20260221_020858_sz36bx
Severity: P3
Service: payment-service

## Root Cause
In src/payment/processor.py, the process_payment() function at line 28 performs `customer_id = order['customer']['id']` without checking if order['customer'] is None. When a guest checkout request arrives with order['customer'] set to None, Python raises TypeError: 'NoneType' object is not subscriptable, resulting in a 500 error from the /charge route. The bug was introduced in commit df1d79d0 and remains unpatched on main despite multiple prior incidents and fix PRs.

## Fix to Apply
In src/payment/processor.py, in the process_payment() function, replace `customer_id = order['customer']['id']` with a null-safe guard: (1) `customer = order.get('customer')`, (2) `if customer is None: raise ValueError('order.customer is required for payment processing')`, (3) `customer_id = customer['id']`. This converts the unhandled TypeError (500 response) into a descriptive ValueError that the /charge route handler in app.py already catches and returns as a 400 response.

## Target File
src/payment/processor.py

## Evidence / Reasoning
Evidence chain: (1) The alert indicates payment-service errors that have since recovered. (2) The only commit in the last 24h is df1d79d0 (initial commit) which introduced the bug. (3) The current main branch file src/payment/processor.py still contains the unguarded access `customer_id = order['customer']['id']` at line 28. (4) Five prior incidents (inc_20260221_000445, inc_20260221_000818, inc_20260221_001853, inc_20260221_005659, inc_20260221_020609) all identified the exact same root cause with 0.97 confidence — TypeError from NoneType subscript access in process_payment() when guest checkout sends null customer. (5) The alert title says '[Recovered]' indicating the error spike was transient, consistent with intermittent guest checkout requests triggering the null customer path. (6) This is a P3 severity — it affects only guest checkout users hitting the /charge endpoint with null customer, not all payment processing. The /charge route catches TypeError and returns 500, so no data corruption occurs, but affected requests fail.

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
