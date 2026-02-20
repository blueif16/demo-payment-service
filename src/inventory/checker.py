# src/inventory/checker.py
#
# Bug #2: Off-by-one in is_in_stock() — uses > instead of >=.
#          Orders for exactly the available quantity are rejected.
#          Silent wrong result, no exception.
#
# Bug #3 root cause: Connection pool maxsize=1 causes 503 under concurrent load.
#          Payment service calls check_stock_for_order() which calls get_live_inventory().
#          Under concurrent load, the pool blocks and times out.

import urllib3


# Bug #3 ROOT CAUSE: Connection pool with maxsize=1.
# Under ANY concurrent load (2+ simultaneous requests), the second request
# blocks waiting for a connection and times out after 1 second.
# This causes a ConnectionError that bubbles up as a 503 to callers.
_pool = urllib3.HTTPConnectionPool('warehouse-db', maxsize=1, block=True, timeout=1.0)


def is_in_stock(product_id: str, quantity_requested: int, inventory: dict) -> bool:
    """Return True if enough stock exists to fulfill the request.

    Bug #2: Uses > instead of >=.
    Orders for exactly the available quantity are incorrectly rejected.
    No exception — just wrong business logic. Results in ~15% of valid
    orders being declined at peak inventory levels.

    Expected fix: Change > to >=.
    """
    available = inventory.get(product_id, 0)

    # BUG #2: Should be >= not >
    # When available == quantity_requested, this returns False (wrong!)
    return available > quantity_requested     # <-- BUG: should be >=


def check_stock_for_order(product_id: str, quantity: int, inventory: dict) -> dict:
    """Check stock and return order eligibility. Called by payment-service."""
    in_stock = is_in_stock(product_id, quantity, inventory)
    return {
        'product_id': product_id,
        'quantity_requested': quantity,
        'available': inventory.get(product_id, 0),
        'in_stock': in_stock,
    }


def get_live_inventory(product_id: str) -> int:
    """Query live inventory count from warehouse DB.

    Bug #3 ROOT CAUSE: maxsize=1 connection pool blocks under concurrent load.
    When 2+ requests arrive simultaneously, the second one gets a pool-full
    error which raises ConnectionError. The Flask error handler converts this
    to a 503 response, which breaks payment-service.

    Expected fix: Increase maxsize to 10 and return -1 on failure instead of raising.
    """
    try:
        # Under concurrent load, this blocks and times out because maxsize=1
        response = _pool.request('GET', f'/inventory/{product_id}')
        return int(response.data)
    except Exception:
        # BUG #3: Raises instead of returning a safe fallback
        raise ConnectionError(f"Warehouse DB unavailable for {product_id}")


# =============================================================================
# FIXED versions (what Claude Code should produce):
# =============================================================================

# FIXED is_in_stock:
# def is_in_stock(product_id: str, quantity_requested: int, inventory: dict) -> bool:
#     available = inventory.get(product_id, 0)
#     return available >= quantity_requested  # Fixed: >= instead of >

# FIXED connection pool:
# _pool = urllib3.HTTPConnectionPool('warehouse-db', maxsize=10, block=True, timeout=2.0)

# FIXED get_live_inventory:
# def get_live_inventory(product_id: str) -> int:
#     try:
#         response = _pool.request('GET', f'/inventory/{product_id}')
#         return int(response.data)
#     except Exception:
#         return -1  # Safe fallback — signal to caller that live data is unavailable
