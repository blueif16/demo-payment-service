# SRE Auto-Fix Instruction

## Incident
ID: inc_20260221_005659_hgfx8m
Severity: P3
Service: payment-service

## Root Cause
In src/payment/processor.py, the process_payment() function at line 12 accesses order['customer']['id'] without a null guard. When a guest checkout request arrives with order['customer'] == None, Python raises TypeError: 'NoneType' object is not subscriptable. The bug was introduced in the initial commit df1d79d0 and has no null-safety check before the nested dictionary access.

## Fix to Apply
In src/payment/processor.py, in the process_payment() function, replace the bare subscript access `customer_id = order['customer']['id']` with a null guard: add `customer = order.get('customer')` followed by `if customer is None: raise ValueError("order.customer is required for payment processing")`, then use `customer_id = customer['id']`. This converts an unhandled TypeError into a descriptive ValueError that the /charge endpoint already catches and returns as a 400.

## Target File
src/payment/processor.py

## Evidence / Reasoning
1. Stack trace pinpoints src/payment/processor.py line 12: customer_id = order['customer']['id'] raising TypeError when order['customer'] is None. 2. Source code inspection confirms no null guard exists before the nested access — the bug is annotated in the file as Bug #1. 3. The only deploy (df1d79d0) is the initial commit containing planted bugs, so this is a latent defect, not a regression. 4. Two exact-match past incidents (inc_20260220_224418_wmjkv1 with 0.97 confidence, inc_20260115_091200_xyz with 0.9 confidence) confirm identical root cause and fix pattern: add order.get('customer') null guard. 5. Severity remains P3: guest checkout is a subset of payment flows, the /charge endpoint catches TypeError and returns 500 (degraded but not total outage), and no data loss occurs — the payment simply fails to process for guest users. The fix is well-established and low-risk.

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
