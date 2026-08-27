from odoo.exceptions import UserError
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon
from odoo.addons.sale.tests.common import SaleCommon


@tagged('post_install', '-at_install')
class TestSaleOrderLineLock(AccountTestInvoicingCommon, SaleCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.sale_order.action_confirm()
        cls.invoice = cls.sale_order._create_invoices()
        cls.invoiced_line = cls.sale_order.order_line.filtered('invoice_lines')[:1]
        cls.non_invoiced_line = cls.env['sale.order.line'].create({
            'order_id': cls.sale_order.id,
            'product_id': cls.product.id,
            'product_uom_qty': 1.0,
        })

    def test_write_price_unit_blocked_draft_invoice(self):
        self.assertEqual(self.invoice.state, 'draft')
        with self.assertRaises(UserError):
            self.invoiced_line.write({'price_unit': 999.0})

    def test_write_price_unit_blocked_posted_invoice(self):
        self.invoice.action_post()
        with self.assertRaises(UserError):
            self.invoiced_line.write({'price_unit': 999.0})

    def test_write_discount_blocked_invoiced_line(self):
        with self.assertRaises(UserError):
            self.invoiced_line.write({'discount': 50.0})

    def test_write_tax_ids_blocked_invoiced_line(self):
        with self.assertRaises(UserError):
            self.invoiced_line.write({'tax_ids': [(5, 0, 0)]})

    def test_write_price_unit_allowed_no_invoice_lines(self):
        self.assertFalse(self.non_invoiced_line.invoice_lines)
        self.non_invoiced_line.write({'price_unit': 999.0})
        self.assertEqual(self.non_invoiced_line.price_unit, 999.0)

    def test_write_price_unit_allowed_after_invoice_fully_cancelled(self):
        # invoice_lines is a persistent m2m that never clears on cancel, but
        # qty_invoiced (what the view's readonly depends on) drops to 0 once the
        # invoice is fully cancelled — the write-guard must track qty_invoiced's
        # notion of "invoiced", not raw invoice_lines presence, or the UI shows the
        # field as editable while write() still rejects it.
        self.invoice.button_cancel()
        self.assertEqual(self.invoiced_line.qty_invoiced, 0.0)
        self.invoiced_line.write({'price_unit': 999.0})
        self.assertEqual(self.invoiced_line.price_unit, 999.0)

    def test_write_other_field_allowed_on_invoiced_line(self):
        self.invoiced_line.write({'customer_lead': 5.0})
        self.assertEqual(self.invoiced_line.customer_lead, 5.0)

    def _create_downpayment_line(self):
        downpayment_line = self.env['sale.order.line'].create({
            'order_id': self.sale_order.id,
            'is_downpayment': True,
            'name': 'Down Payment',
            'price_unit': 100.0,
        })
        downpayment_line.invoice_lines = self.invoice.invoice_line_ids[:1]
        return downpayment_line

    def test_downpayment_price_unit_write_allowed(self):
        downpayment_line = self._create_downpayment_line()
        downpayment_line.write({'price_unit': 50.0})
        self.assertEqual(downpayment_line.price_unit, 50.0)

    def test_downpayment_tax_ids_write_allowed(self):
        downpayment_line = self._create_downpayment_line()
        downpayment_line.write({'tax_ids': [(5, 0, 0)]})
        self.assertFalse(downpayment_line.tax_ids)

    def test_downpayment_discount_write_still_blocked(self):
        downpayment_line = self._create_downpayment_line()
        with self.assertRaises(UserError):
            downpayment_line.write({'discount': 50.0})
