# tests/test_inventory.py
#
# Tests for Bug #2 — Off-by-one in inventory checker.
#
# With bug:  test_exact_quantity_available FAILS (returns False instead of True)
# With fix:  test_exact_quantity_available PASSES (returns True correctly)

from src.inventory.checker import is_in_stock


def test_exact_quantity_available():
    """Bug #2 test — requesting exactly the available quantity should be in stock.

    With bug: is_in_stock uses >, so 5 > 5 is False — test FAILS.
    With fix: is_in_stock uses >=, so 5 >= 5 is True — test PASSES.
    """
    inventory = {'SKU-001': 5}
    assert is_in_stock('SKU-001', 5, inventory) is True


def test_more_than_available():
    """Requesting more than available — should always return False."""
    inventory = {'SKU-001': 3}
    assert is_in_stock('SKU-001', 5, inventory) is False


def test_less_than_available():
    """Requesting less than available — should always return True."""
    inventory = {'SKU-001': 10}
    assert is_in_stock('SKU-001', 5, inventory) is True


def test_zero_stock():
    """No stock at all — should return False."""
    inventory = {'SKU-001': 0}
    assert is_in_stock('SKU-001', 1, inventory) is False


def test_unknown_product():
    """Product not in inventory dict — should return False."""
    inventory = {'SKU-001': 10}
    assert is_in_stock('SKU-999', 1, inventory) is False


def test_request_zero_quantity():
    """Requesting 0 of anything — should be in stock (>= 0 is always True for non-negative)."""
    inventory = {'SKU-001': 5}
    assert is_in_stock('SKU-001', 0, inventory) is True
