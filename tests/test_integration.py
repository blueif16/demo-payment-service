# tests/test_integration.py
#
# Tests for Bug #3 — Cross-service cascading failure.
#
# payment-service calls inventory-service. When inventory returns 503
# (due to connection pool bug), payment-service should handle it gracefully.
#
# With bug:  test_order_with_inventory_503 FAILS (unhandled HTTPError)
# With fix:  test_order_with_inventory_503 PASSES (returns error dict)

from unittest.mock import patch, Mock
from src.payment.processor import process_order


def test_order_with_inventory_503():
    """Bug #3 test — payment service should handle inventory 503 gracefully.

    With bug: requests.get().raise_for_status() throws unhandled Exception.
    With fix: try/except catches the error and returns {'status': 'error', ...}.
    """
    mock_resp = Mock()
    mock_resp.status_code = 503
    mock_resp.raise_for_status.side_effect = Exception("503 Service Unavailable")
    mock_resp.json.return_value = {}

    with patch('src.payment.processor.requests.get', return_value=mock_resp):
        result = process_order({
            'product_id': 'SKU-001',
            'quantity': 1,
            'customer': {'id': 'cus_123'},
            'amount': 1000,
        })
        assert result['status'] == 'error'
        assert 'unavailable' in result['reason'].lower()


def test_order_happy_path():
    """Full order flow when everything works — inventory in stock, payment succeeds."""
    mock_resp = Mock()
    mock_resp.status_code = 200
    mock_resp.raise_for_status.return_value = None
    mock_resp.json.return_value = {
        'in_stock': True,
        'product_id': 'SKU-001',
        'quantity_requested': 1,
        'available': 5,
    }

    with patch('src.payment.processor.requests.get', return_value=mock_resp):
        result = process_order({
            'product_id': 'SKU-001',
            'quantity': 1,
            'customer': {'id': 'cus_123'},
            'amount': 1000,
        })
        assert result['status'] == 'success'
        assert 'charge_id' in result


def test_order_out_of_stock():
    """Inventory says out of stock — should decline, not crash."""
    mock_resp = Mock()
    mock_resp.status_code = 200
    mock_resp.raise_for_status.return_value = None
    mock_resp.json.return_value = {
        'in_stock': False,
        'product_id': 'SKU-003',
        'quantity_requested': 1,
        'available': 0,
    }

    with patch('src.payment.processor.requests.get', return_value=mock_resp):
        result = process_order({
            'product_id': 'SKU-003',
            'quantity': 1,
            'customer': {'id': 'cus_123'},
            'amount': 1000,
        })
        assert result['status'] == 'declined'
        assert result['reason'] == 'out_of_stock'


def test_order_with_inventory_timeout():
    """Inventory service times out — should handle gracefully."""
    import requests as req_lib

    with patch('src.payment.processor.requests.get',
               side_effect=req_lib.exceptions.Timeout("Connection timed out")):
        result = process_order({
            'product_id': 'SKU-001',
            'quantity': 1,
            'customer': {'id': 'cus_123'},
            'amount': 1000,
        })
        assert result['status'] == 'error'
        assert 'unavailable' in result['reason'].lower() or 'timeout' in result['reason'].lower()
