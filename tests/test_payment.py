# tests/test_payment.py
#
# Tests for Bug #1 — NullPointerException in payment processor.
#
# With bug:  test_payment_with_null_customer FAILS (TypeError raised, not ValueError)
# With fix:  test_payment_with_null_customer PASSES (ValueError raised correctly)

import pytest
from src.payment.processor import process_payment


def test_payment_with_valid_customer():
    """Happy path — should always pass."""
    order = {'customer': {'id': 'cus_123'}, 'amount': 1000}
    result = process_payment(order)
    assert result['status'] == 'success'
    assert 'charge_id' in result


def test_payment_with_null_customer():
    """Bug #1 test — null customer should raise ValueError, not TypeError.

    With bug: order['customer'] is None, accessing ['id'] throws TypeError.
    With fix: null guard catches None customer, raises ValueError with message.
    """
    order = {'customer': None, 'amount': 1000}
    with pytest.raises(ValueError, match="customer.*required"):
        process_payment(order)


def test_payment_with_missing_customer_key():
    """Edge case — order dict missing 'customer' key entirely."""
    order = {'amount': 1000}
    with pytest.raises((KeyError, ValueError)):
        process_payment(order)


def test_payment_with_zero_amount():
    """Happy path with edge case amount."""
    order = {'customer': {'id': 'cus_456'}, 'amount': 0}
    result = process_payment(order)
    assert result['status'] == 'success'
