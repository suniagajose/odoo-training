{
    "name": "Sale Invoice Lock",
    "version": "19.0.1.0.0",
    "summary": "Block price/discount/tax changes and cancellation on invoiced sale orders",
    "description": """
Sale Invoice Lock
==================

Protects confirmed sale orders whose lines have already been invoiced:

* ``sale.order.line.write()`` rejects changes to ``price_unit``, ``discount``
  or ``tax_ids`` on lines that already have invoice lines, regardless of the
  linked invoice's state (draft or posted). Downpayment lines are exempt for
  ``price_unit``/``tax_ids`` only (core rewrites them on invoice post/cancel).
* ``sale.order.action_cancel()`` is rejected when at least one linked invoice
  is posted. Cancelling with only draft invoices still auto-cancels them, but
  now logs a chatter message listing the cancelled invoices.
    """,
    "author": "suniagajose",
    "category": "Sales/Sales",
    "depends": ["sale", "account"],
    "data": [
        "views/sale_order_views.xml",
    ],
    "installable": True,
    "application": False,
    "auto_install": False,
    "license": "LGPL-3",
}
