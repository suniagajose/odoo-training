from odoo.exceptions import UserError
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon
from odoo.addons.sale.tests.common import SaleCommon


@tagged('post_install', '-at_install')
class TestSaleOrderCancel(AccountTestInvoicingCommon, SaleCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.sale_order.action_confirm()

    def test_action_cancel_blocked_when_invoice_posted(self):
        invoice = self.sale_order._create_invoices()
        invoice.action_post()
        with self.assertRaises(UserError):
            self.sale_order.action_cancel()
        self.assertEqual(self.sale_order.state, 'sale')

    def test_action_cancel_blocked_with_one_posted_one_draft(self):
        invoice1 = self.sale_order._create_invoices()
        invoice1.action_post()

        new_line = self.env['sale.order.line'].create({
            'order_id': self.sale_order.id,
            'product_id': self.product.id,
            'product_uom_qty': 1.0,
        })
        invoice2 = self.sale_order._create_invoices()
        self.assertEqual(invoice2.state, 'draft')
        self.assertEqual(len(self.sale_order.invoice_ids), 2)

        with self.assertRaises(UserError):
            self.sale_order.action_cancel()
        self.assertEqual(self.sale_order.state, 'sale')

    def test_action_cancel_auto_cancels_draft_invoices(self):
        invoice = self.sale_order._create_invoices()
        self.assertEqual(invoice.state, 'draft')
        self.sale_order.action_cancel()
        self.assertEqual(self.sale_order.state, 'cancel')
        self.assertEqual(invoice.state, 'cancel')

    def test_action_cancel_posts_chatter_message_for_cancelled_invoices(self):
        self.sale_order._create_invoices()
        message_count_before = len(self.sale_order.message_ids)
        self.sale_order.action_cancel()
        messages_after = self.sale_order.message_ids
        self.assertGreater(len(messages_after), message_count_before)
        self.assertTrue(any(
            'automatically cancelled' in (m.body or '') for m in messages_after
        ))

    def test_direct_action_cancel_method_blocked_when_invoice_posted(self):
        # core callers such as the mass-cancel wizard and the portal quote-decline
        # flow call _action_cancel() directly, bypassing action_cancel() — the guard
        # must live in _action_cancel() itself to cover those entry points too.
        invoice = self.sale_order._create_invoices()
        invoice.action_post()
        with self.assertRaises(UserError):
            self.sale_order._action_cancel()
        self.assertEqual(self.sale_order.state, 'sale')

    def test_action_cancel_no_invoices_unaffected(self):
        self.assertFalse(self.sale_order.invoice_ids)
        self.sale_order.action_cancel()
        self.assertEqual(self.sale_order.state, 'cancel')
        messages_after = self.sale_order.message_ids
        self.assertFalse(any(
            'automatically cancelled' in (m.body or '') for m in messages_after
        ))
