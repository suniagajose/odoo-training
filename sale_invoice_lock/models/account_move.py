from odoo import models


class AccountMove(models.Model):
    _inherit = 'account.move'

    def action_post(self):
        return super(AccountMove, self.with_context(skip_invoiced_line_check=True)).action_post()

    def button_cancel(self):
        return super(AccountMove, self.with_context(skip_invoiced_line_check=True)).button_cancel()
