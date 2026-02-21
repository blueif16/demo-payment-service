# SRE Auto-Fix Instruction

## Incident
ID: inc_20260221_003758_fia5ih
Severity: P3
Service: payment-service

## Root Cause
In src/payment/processor.py, the process_payment() function at line 28 performs `customer_id = order['customer']['id']` without checking if order['customer'] is None. When a guest checkout request arrives with order['customer'] set to None, Python raises TypeError: 'NoneType' object is not subscriptable, resulting in a 500 error. The bug was introduced in commit df1d79d0 and remains unpatched on main.

## Fix to Apply
In src/payment/processor.py, in the process_payment() function, replace the bare subscript `customer_id = order['customer']['id']` with a null-safe guard: (1) `customer = order.get('customer')`, (2) `if customer is None: raise ValueError('order.customer is required for payment processing')`, (3) `customer_id = customer['id']`. This converts the unhandled TypeError (500 response) into a descriptive ValueError that the /charge route handler in app.py already catches and returns as a 400 response.

## Target File
src/payment/processor.py

## Evidence / Reasoning
Evidence chain: (1) The alert fired on sre.app.errors > 1.0 for payment-service. (2) The only deploy in the last 24h is df1d79d0 which initialized the service with deliberately planted bugs. (3) Examining src/payment/processor.py on main confirms the bug: `customer_id = order['customer']['id']` has no null guard for guest checkout where customer is None. (4) The knowledge graph returned 5 identical past incidents on the same service, all with P3 severity and 0.97 confidence, all pointing to the same TypeError in process_payment(). (5) A fix PR (#1) was already opened for a prior incident but the buggy code is still live on main, confirming the fix has not been merged. (6) Severity is P3: the /charge endpoint returns 500 for guest checkout requests, but non-guest checkouts and other endpoints remain functional — partial degradation with a subset of users affected.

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
