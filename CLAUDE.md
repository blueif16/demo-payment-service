# SRE Auto-Fix Instruction

## Incident
ID: inc_20260221_003957_94isbc
Severity: P1
Service: payment-service

## Root Cause
In src/payment/processor.py, the process_payment() function at line 28 performs `customer_id = order['customer']['id']` without checking if order['customer'] is None. When a guest checkout request arrives with order['customer'] set to None, Python raises TypeError: 'NoneType' object is not subscriptable, resulting in a 500 error from the /charge route. The bug was introduced in commit df1d79d0 and remains unpatched on main.

## Fix to Apply
In src/payment/processor.py, in the process_payment() function, replace `customer_id = order['customer']['id']` with a null-safe guard: (1) `customer = order.get('customer')`, (2) `if customer is None: raise ValueError('order.customer is required for payment processing')`, (3) `customer_id = customer['id']`. This converts the unhandled TypeError (500 response) into a descriptive ValueError that the /charge route handler in app.py already catches and returns as a 400 response.

## Target File
src/payment/processor.py

## Evidence / Reasoning
Evidence chain: (1) The alert indicates sre.app.errors > 2.0 for payment-service over the last 5 minutes. (2) Only one deploy exists in the last 24h: commit df1d79d0, which is the initial commit containing planted bugs. (3) The source code at src/payment/processor.py line 28 shows `customer_id = order['customer']['id']` with no null guard — when order['customer'] is None (guest checkout), Python raises TypeError: 'NoneType' object is not subscriptable. (4) The /charge route in app.py catches TypeError but returns it as a 500 error, not a 400. (5) Five prior incidents (inc_20260220_235904, inc_20260221_000323, inc_20260221_000445, inc_20260221_000818, inc_20260221_001853) all identify this exact same bug with 0.97 confidence. (6) A fix PR exists (https://github.com/blueif16/demo-payment-service/pull/1) but the bug remains unpatched on main. Severity upgraded to P1 because this is a payment processing flow — every guest checkout request results in a 500 error, meaning revenue-impacting payment failures for all guest users.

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
