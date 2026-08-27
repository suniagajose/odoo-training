from odoo.exceptions import UserError
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon
from odoo.addons.sale.tests.common import SaleCommon


@tagged('post_install', '-at_install')
class TestDownpaymentRegression(AccountTestInvoicingCommon, SaleCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.sale_order.action_confirm()
        cls.wizard_context = {
            'active_model': 'sale.order',
            'active_ids': cls.sale_order.ids,
            'active_id': cls.sale_order.id,
        }

    def _create_downpayment_invoice(self):
        wizard = self.env['sale.advance.payment.inv'].with_context(self.wizard_context).create({
            'advance_payment_method': 'fixed',
            'fixed_amount': 50.0,
        })
        wizard.create_invoices()
        return self.sale_order.invoice_ids.sorted('id')[-1:]

    def test_downpayment_invoice_action_post_still_works(self):
        invoice = self._create_downpayment_invoice()
        downpayment_line = self.sale_order.order_line.filtered(
            lambda l: l.is_downpayment and not l.display_type
        )
        # Force a value that diverges from what the invoice will recompute,
        # so a real change (not just "no crash") is observable after posting.
        downpayment_line.with_context(skip_invoiced_line_check=True).write({'price_unit': 1.0})
        self.assertEqual(downpayment_line.price_unit, 1.0)

        invoice.action_post()

        self.assertEqual(invoice.state, 'posted')
        self.assertNotEqual(downpayment_line.price_unit, 1.0)
        self.assertEqual(downpayment_line.tax_ids, downpayment_line.invoice_lines.tax_ids)

    def test_downpayment_invoice_button_cancel_still_works(self):
        invoice = self._create_downpayment_invoice()
        invoice.action_post()
        downpayment_line = self.sale_order.order_line.filtered(
            lambda l: l.is_downpayment and not l.display_type
        )
        price_before_cancel = downpayment_line.price_unit

        invoice.button_cancel()

        self.assertEqual(invoice.state, 'cancel')
        self.assertNotEqual(downpayment_line.price_unit, price_before_cancel)

    def test_context_flag_not_honored_from_external_write(self):
        # A regular invoice for the original order lines - nothing outside
        # account_move.py's action_post/button_cancel ever sets the context
        # flag, so an ordinary write() on an invoiced non-downpayment line
        # must still be blocked exactly like in Phase 1.
        self.sale_order._create_invoices()
        invoiced_line = self.sale_order.order_line.filtered(
            lambda l: l.invoice_lines and not l.is_downpayment
        )[:1]
        self.assertTrue(invoiced_line)
        with self.assertRaises(UserError):
            invoiced_line.write({'price_unit': 999.0})

        # A downpayment invoice - 'discount' is never exempted, context
        # flag or not, since the escape hatch only covers price_unit/tax_ids.
        self._create_downpayment_invoice()
        downpayment_line = self.sale_order.order_line.filtered(
            lambda l: l.is_downpayment and not l.display_type
        )
        with self.assertRaises(UserError):
            downpayment_line.write({'discount': 10.0})
