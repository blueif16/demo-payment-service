# src/payment/processor.py
#
# Bug #1: NullPointerException when order['customer'] is None (guest checkout).
#          Triggers TypeError at line with customer_id = order['customer']['id']
#
# Bug #3 victim: process_order() calls inventory service, doesn't handle 503.
#                Crashes with unhandled HTTPError when inventory is overloaded.

import requests

# URL of the inventory service (for cross-service calls in Bug #3)
INVENTORY_SERVICE_URL = "http://inventory-service:5002"


def process_payment(order: dict) -> dict:
    """Process a payment order. order must have 'customer' and 'amount' keys.

    Bug #1: No null check on order['customer'] before accessing nested fields.
    When order['customer'] is None (guest checkout flow), this throws:
        TypeError: 'NoneType' object is not subscriptable

    Expected fix: Add null guard before accessing customer['id'].
    """
    # BUG #1: No null check — crashes when order['customer'] is None
    customer = order.get('customer')
    if customer is None:
        raise ValueError('order.customer is required for payment processing')
    customer_id = customer['id']
    amount = order['amount']

    # Simulate Stripe charge (don't actually call Stripe in demo)
    charge_id = f"ch_simulated_{customer_id}_{amount}"
    return {'status': 'success', 'charge_id': charge_id}


def process_order(order: dict) -> dict:
    """Full order flow: check stock, then charge.

    Bug #3 victim: No error handling for non-200 responses from inventory service.
    When inventory returns 503 (due to connection pool bug in checker.py),
    this raises requests.exceptions.HTTPError.

    The stack trace points HERE, but the root cause is in inventory-service's
    connection pool config (checker.py maxsize=1).

    Expected fix: Add try/except around the inventory service call.
    """
    product_id = order.get('product_id', 'SKU-001')
    quantity = order.get('quantity', 1)

    # Call inventory service to check stock
    # BUG #3 VICTIM: No error handling for non-200 responses
    resp = requests.get(
        f"{INVENTORY_SERVICE_URL}/check-stock",
        params={'product_id': product_id, 'quantity': quantity},
        timeout=5,
    )
    resp.raise_for_status()  # <-- CRASH: raises HTTPError on 503 from inventory

    stock_result = resp.json()
    if not stock_result.get('in_stock'):
        return {'status': 'declined', 'reason': 'out_of_stock'}

    # Proceed to payment
    return process_payment(order)


# =============================================================================
# FIXED versions (commented out — what Claude Code should produce):
# =============================================================================

# FIXED process_payment:
# def process_payment(order: dict) -> dict:
#     customer = order.get('customer')
#     if customer is None:
#         raise ValueError("order.customer is required for payment processing")
#     customer_id = customer['id']
#     amount = order['amount']
#     charge_id = f"ch_simulated_{customer_id}_{amount}"
#     return {'status': 'success', 'charge_id': charge_id}

# FIXED process_order:
# def process_order(order: dict) -> dict:
#     product_id = order.get('product_id', 'SKU-001')
#     quantity = order.get('quantity', 1)
#     try:
#         resp = requests.get(
#             f"{INVENTORY_SERVICE_URL}/check-stock",
#             params={'product_id': product_id, 'quantity': quantity},
#             timeout=5,
#         )
#         resp.raise_for_status()
#     except requests.exceptions.RequestException as e:
#         return {'status': 'error', 'reason': f'Inventory service unavailable: {str(e)}'}
#     stock_result = resp.json()
#     if not stock_result.get('in_stock'):
#         return {'status': 'declined', 'reason': 'out_of_stock'}
#     return process_payment(order)
