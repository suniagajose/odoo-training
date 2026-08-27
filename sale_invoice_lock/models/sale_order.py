from markupsafe import Markup

from odoo import _, models
from odoo.exceptions import UserError


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    def _action_cancel(self):
        posted_invoices_by_order = {
            order: order.invoice_ids.filtered(lambda inv: inv.state == 'posted')
            for order in self
        }
        orders_with_posted_invoices = self.browse(
            order.id for order, invoices in posted_invoices_by_order.items() if invoices
        )
        if orders_with_posted_invoices:
            posted_invoices = self.env['account.move'].union(
                *posted_invoices_by_order.values()
            )
            raise UserError(_(
                "You cannot cancel order(s) %(orders)s: they have posted invoice(s) "
                "%(invoices)s. You must first cancel or credit the related invoices.",
                orders=', '.join(orders_with_posted_invoices.mapped('display_name')),
                invoices=', '.join(posted_invoices.mapped('display_name')),
            ))
        draft_invoices_by_order = {
            order: order.invoice_ids.filtered(lambda inv: inv.state == 'draft')
            for order in self
        }
        res = super()._action_cancel()
        for order, draft_invoices in draft_invoices_by_order.items():
            if draft_invoices:
                order.message_post(body=_(
                    "The following draft invoice(s) were automatically cancelled: %s",
                    Markup(', ').join(inv._get_html_link() for inv in draft_invoices),
                ))
        return res
