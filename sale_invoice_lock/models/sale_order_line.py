from odoo import _, models
from odoo.exceptions import UserError

PROTECTED_FIELDS = {'price_unit', 'discount', 'tax_ids'}
DOWNPAYMENT_EXEMPT_FIELDS = {'price_unit', 'tax_ids'}


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    def write(self, vals):
        fields_to_check = PROTECTED_FIELDS & set(vals.keys())
        if fields_to_check and not self.env.context.get('skip_invoiced_line_check'):
            invoiced_lines = self.filtered(
                lambda line: line.invoice_lines.filtered(lambda l: l.parent_state != 'cancel')
            )
            non_downpayment_invoiced_lines = invoiced_lines.filtered(lambda line: not line.is_downpayment)
            blocked_fields = set()
            blocked_lines = self.browse()
            for field_name in fields_to_check:
                lines = non_downpayment_invoiced_lines if field_name in DOWNPAYMENT_EXEMPT_FIELDS else invoiced_lines
                if lines:
                    blocked_fields.add(field_name)
                    blocked_lines |= lines
            if blocked_fields:
                raise UserError(_(
                    "You cannot modify %(fields)s on order line(s) that have already been "
                    "invoiced: %(lines)s",
                    fields=', '.join(sorted(blocked_fields)),
                    lines=', '.join(blocked_lines.mapped('display_name')),
                ))
        return super().write(vals)
