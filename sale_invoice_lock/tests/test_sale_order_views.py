from lxml import etree

from odoo.tests import tagged

from odoo.addons.sale.tests.common import SaleCommon


@tagged('post_install', '-at_install')
class TestSaleOrderViews(SaleCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._enable_discounts()

    def _get_readonly(self, arch, field_name, ancestor_tag):
        """Return the 'readonly' attribute of the first <field name="field_name">
        found under the given ancestor tag (form/list/kanban) inside order_line."""
        order_line_field = arch.xpath("//field[@name='order_line']")[0]
        ancestor = order_line_field.xpath(f"./{ancestor_tag}")[0]
        field_node = ancestor.xpath(f".//field[@name='{field_name}']")[0]
        return field_node.get('readonly')

    def test_view_modifiers_reflect_qty_invoiced(self):
        arch = etree.fromstring(self.env['sale.order'].get_view(view_type='form')['arch'])

        for ancestor_tag, field_name in [
            ('form', 'price_unit'),
            ('form', 'discount'),
            ('list', 'discount'),
            ('kanban', 'price_unit'),
            ('kanban', 'discount'),
        ]:
            readonly = self._get_readonly(arch, field_name, ancestor_tag)
            self.assertIsNotNone(
                readonly, f"{field_name} in {ancestor_tag} fragment has no readonly modifier"
            )
            self.assertIn('qty_invoiced', readonly)

        # price_unit in the list fragment was already protected by core - unaffected
        list_price_unit_readonly = self._get_readonly(arch, 'price_unit', 'list')
        self.assertIn('qty_invoiced', list_price_unit_readonly)
