# SRE Auto-Fix Instruction

## Incident
ID: inc_20260221_021958_oxakci
Severity: P3
Service: payment-service

## Root Cause
In src/payment/processor.py, the process_payment() function at line 28 performs `customer_id = order['customer']['id']` without checking if order['customer'] is None. When a guest checkout request arrives with order['customer'] set to None, Python raises TypeError: 'NoneType' object is not subscriptable, resulting in a 500 error from the /charge route. The bug was introduced in the initial commit df1d79d0 and remains unpatched on main despite at least 7 fix PRs opened across prior incidents (PRs #1–#7) — none have been merged.

## Fix to Apply
In src/payment/processor.py, in the process_payment() function, replace `customer_id = order['customer']['id']` with a null-safe guard: (1) `customer = order.get('customer')`, (2) `if customer is None: raise ValueError('order.customer is required for payment processing')`, (3) `customer_id = customer['id']`. This converts the unhandled TypeError (500 response) into a descriptive ValueError that the /charge route handler in app.py already catches and returns as a 400 response. CRITICAL: one of the existing fix PRs must actually be merged to main to stop this recurring incident.

## Target File
src/payment/processor.py

## Evidence / Reasoning
Evidence chain: (1) The alert fired on sre.app.errors > 1.0 for payment-service. (2) The source code on main at src/payment/processor.py line 28 still contains the unguarded access `order['customer']['id']` with no null check — confirmed by reading the file. (3) The only commit in the last 24h is the initial commit df1d79d0 which introduced the bug; no fix has been deployed. (4) There are at least 8 prior incidents (exact matches and same-service matches) all identifying the identical root cause — TypeError from NoneType guest checkout orders hitting process_payment(). (5) Multiple fix PRs (#1–#7) have been opened but none merged, so the bug keeps recurring. The error is confined to guest checkout flows (where customer is None), which limits blast radius to a subset of payment attempts — consistent with P3 severity rather than P1, as non-guest checkouts are unaffected.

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
