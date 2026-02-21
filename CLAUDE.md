# SRE Auto-Fix Instruction

## Incident
ID: inc_20260221_031250_5zam1s
Severity: P3
Service: payment-service

## Root Cause
In src/payment/processor.py, the process_payment() function at line 12 performs `customer_id = order['customer']['id']` without any null check on `order['customer']`. When a guest checkout request arrives with `order['customer']` set to None, Python raises `TypeError: 'NoneType' object is not subscriptable`. The bug was introduced in the initial commit df1d79d0 and has never been patched on main.

## Fix to Apply
In src/payment/processor.py, in the process_payment() function, replace the bare subscript `customer_id = order['customer']['id']` with a null-safe guard: add `customer = order.get('customer')`, then `if customer is None: raise ValueError("order.customer is required for payment processing")`, then `customer_id = customer['id']`. This converts the unhandled TypeError crash into a descriptive ValueError that the /charge Flask route already catches and returns as a 400 response.

## Target File
src/payment/processor.py

## Evidence / Reasoning
Evidence chain: (1) The stack trace points to src/payment/processor.py line 12: `customer_id = order['customer']['id']` raising TypeError when order['customer'] is None. (2) Source code inspection confirms there is no null guard before the nested dictionary access in process_payment(). (3) The only deploy in the last 24h is the initial commit df1d79d0 which introduced this code with explicitly annotated planted bugs. (4) Five exact-match past incidents (inc_20260220_224418_wmjkv1, inc_20260221_020609_fvdgx7, inc_20260221_005659_hgfx8m, inc_20260221_001853_vd31g9, inc_20260115_091200_xyz) all confirm the identical root cause: null dereference on order['customer'] during guest checkout flow. All resolved with the same null-guard fix pattern. (5) Severity is P3: this affects guest checkout users specifically (subset of traffic), the /charge endpoint catches the TypeError and returns a 500 rather than crashing the entire service, and no data loss occurs. Revenue impact is limited to failed guest checkout payments, not all payments.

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
