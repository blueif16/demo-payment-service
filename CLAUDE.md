# SRE Auto-Fix Instruction

## Incident
ID: inc_20260221_020609_fvdgx7
Severity: P3
Service: payment-service

## Root Cause
In src/payment/processor.py, the process_payment() function at line 12 performs `customer_id = order['customer']['id']` without any null check on order['customer']. When a guest checkout request arrives with order['customer'] == None, Python raises `TypeError: 'NoneType' object is not subscriptable`. This bug was introduced in the initial commit df1d79d0 and has never been fixed.

## Fix to Apply
In src/payment/processor.py, in the process_payment() function, replace the bare subscript `customer_id = order['customer']['id']` with a null guard: add `customer = order.get('customer')`, then `if customer is None: raise ValueError("order.customer is required for payment processing")`, then `customer_id = customer['id']`. This converts the unhandled TypeError crash into a descriptive ValueError that the /charge endpoint already handles with a 400 response.

## Target File
src/payment/processor.py

## Evidence / Reasoning
1. Stack trace points directly to src/payment/processor.py line 12: `customer_id = order['customer']['id']` raising TypeError: 'NoneType' object is not subscriptable. 2. Source code inspection confirms there is no null guard on order['customer'] before nested access. 3. The only deploy in the last 24h is the initial commit df1d79d0 which introduced the bug (code comments explicitly annotate it as Bug #1). 4. Three exact-match past incidents (inc_20260220_224418_wmjkv1, inc_20260115_091200_xyz) confirm the same root cause: guest checkout flow sends order['customer'] as None. 5. The past incident inc_20260115_091200_xyz was resolved with the same fix pattern (order.get('customer') + ValueError guard) at 0.9 confidence. 6. Severity remains P3: this affects guest checkout payments specifically (not all payments), no data loss occurs, and the error is caught by the Flask endpoint handler returning a 500. Non-guest checkout payments continue to work normally.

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
