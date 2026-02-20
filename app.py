"""
demo-payment-service — Flask application entry point.

A small Python Flask service with three deliberately planted bugs:
  Bug #1: NullPointer in payment processor (P3, auto_fix path)
  Bug #2: Off-by-one in inventory checker (P3, auto_draft path)
  Bug #3: Cross-service cascade failure (P2, needs_human path)

Each bug produces real Python errors with real stack traces.
Datadog's ddtrace auto-instruments Flask for APM.
"""

import os
import json
from flask import Flask, request, jsonify

# Datadog APM auto-instrumentation
try:
    from ddtrace import tracer, patch_all
    patch_all()
except ImportError:
    pass

from src.payment.processor import process_payment, process_order
from src.inventory.checker import is_in_stock, check_stock_for_order, get_live_inventory

app = Flask(__name__)

# Simulated inventory database
INVENTORY_DB = {
    'SKU-001': 5,
    'SKU-002': 100,
    'SKU-003': 0,
    'SKU-004': 1,
}


@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint."""
    return jsonify({'status': 'healthy', 'service': 'payment-service'})


@app.route('/charge', methods=['POST'])
def charge():
    """
    Process a payment charge.

    Bug #1 trigger: POST with {"customer": null, "amount": 500}
    Happy path: POST with {"customer": {"id": "cus_123"}, "amount": 500}
    """
    order = request.get_json(force=True)
    try:
        result = process_payment(order)
        return jsonify(result), 200
    except TypeError as e:
        # Bug #1 surfaces here as TypeError
        return jsonify({'error': str(e), 'type': 'TypeError'}), 500
    except ValueError as e:
        # Fixed version raises ValueError for null customer
        return jsonify({'error': str(e), 'type': 'ValueError'}), 400
    except Exception as e:
        return jsonify({'error': str(e), 'type': type(e).__name__}), 500


@app.route('/check-stock', methods=['GET'])
def check_stock():
    """
    Check inventory stock for a product.

    Bug #2: Returns incorrect result when quantity == available stock.
    Query params: product_id, quantity
    """
    product_id = request.args.get('product_id', 'SKU-001')
    quantity = int(request.args.get('quantity', 1))

    result = check_stock_for_order(product_id, quantity, INVENTORY_DB)
    return jsonify(result), 200


@app.route('/order', methods=['POST'])
def order():
    """
    Full order flow: check stock → process payment.

    Bug #3 trigger: Send 5-10 concurrent requests. Inventory service's
    connection pool (maxsize=1) saturates, returns errors, and payment
    service crashes with unhandled HTTPError.

    Body: {"product_id": "SKU-001", "quantity": 1, "customer": {"id": "cus_123"}, "amount": 500}
    """
    order_data = request.get_json(force=True)
    try:
        result = process_order(order_data)
        return jsonify(result), 200
    except Exception as e:
        return jsonify({
            'error': str(e),
            'type': type(e).__name__,
        }), 500


@app.route('/inventory/<product_id>', methods=['GET'])
def inventory_lookup(product_id):
    """
    Direct inventory lookup — used by get_live_inventory() in checker.py.
    Simulates the warehouse DB endpoint.
    """
    count = INVENTORY_DB.get(product_id, 0)
    return str(count), 200


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5001))
    app.run(host='0.0.0.0', port=port, debug=True)
