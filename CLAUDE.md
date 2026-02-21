# SRE Auto-Fix Instruction

## Incident
ID: inc_20260221_001853_vd31g9
Severity: P3
Service: payment-service

## Root Cause
In src/payment/processor.py, the process_payment() function accesses order['customer']['id'] without checking if order['customer'] is None. When a guest checkout request arrives with order['customer'] == None, Python raises TypeError: 'NoneType' object is not subscriptable. The bug was introduced in commit df1d79d0 and has no null guard for the nested dictionary access.

## Fix to Apply
In src/payment/processor.py, in the process_payment() function, replace the bare subscript `customer_id = order['customer']['id']` with a null-safe guard: add `customer = order.get('customer')` followed by `if customer is None: raise ValueError("order.customer is required for payment processing")`, then use `customer_id = customer['id']`. This converts the unhandled TypeError crash into a descriptive ValueError that the Flask route handler already catches and returns as a 400 response.

## Target File
src/payment/processor.py

## Evidence / Reasoning
Evidence chain: (1) Stack trace points to src/payment/processor.py line 12: customer_id = order['customer']['id'] throwing TypeError when order['customer'] is None. (2) Source code inspection confirms no null guard exists on order['customer'] before nested access. (3) The only deploy in 24h is commit df1d79d0 which introduced this code with the bug explicitly annotated. (4) Two exact-match past incidents (inc_20260220_224418_wmjkv1 at 0.97 confidence and inc_20260115_091200_xyz at 0.9 confidence) confirm identical root cause and fix pattern. (5) The fix pattern (using order.get('customer') with a None check raising ValueError) is already validated by past incident inc_20260115_091200_xyz. (6) Severity is P3: this affects only guest checkout flows (subset of users), payment processing for authenticated users with valid customer objects continues to work, and the error is caught by the Flask route handler returning a 500 rather than crashing the entire service.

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
