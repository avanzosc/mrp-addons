# Copyright 2026 Oihane Crucelaegui - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
from odoo import Command, fields
from odoo.tests import TransactionCase, tagged

from odoo.addons.mrp_production_parent.init_hooks import post_init_hook


@tagged("post_install", "-at_install")
class TestMrpProductionParent(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.warehouse = cls.env["stock.warehouse"].search(
            [("company_id", "=", cls.env.company.id)], limit=1
        )
        mto_route = cls.warehouse.mto_pull_id.route_id
        mto_route.active = True
        cls.routes = mto_route | cls.warehouse.manufacture_pull_id.route_id
        cls.partner = cls.env["res.partner"].create({"name": "Test Customer"})
        cls.raw_material = cls._create_product("Raw Material", routes=False)
        cls.subcomponent = cls._create_product("Subcomponent")
        cls.component = cls._create_product("Component")
        cls.finished = cls._create_product("Finished")
        cls._create_bom(cls.subcomponent, cls.raw_material)
        cls._create_bom(cls.component, cls.subcomponent)
        cls._create_bom(cls.finished, cls.component)

    @classmethod
    def _create_product(cls, name, routes=True):
        return cls.env["product.product"].create(
            {
                "name": name,
                "type": "consu",
                "is_storable": True,
                "route_ids": [Command.set(cls.routes.ids if routes else [])],
            }
        )

    @classmethod
    def _create_bom(cls, product, component):
        return cls.env["mrp.bom"].create(
            {
                "product_tmpl_id": product.product_tmpl_id.id,
                "product_qty": 1.0,
                "bom_line_ids": [
                    Command.create({"product_id": component.id, "product_qty": 1.0})
                ],
            }
        )

    @classmethod
    def _create_sale(cls, *product_qtys):
        return cls.env["sale.order"].create(
            {
                "partner_id": cls.partner.id,
                "commitment_date": fields.Datetime.to_datetime("2030-01-15 10:00:00"),
                "order_line": [
                    Command.create({"product_id": product.id, "product_uom_qty": qty})
                    for product, qty in product_qtys
                ],
            }
        )

    def _confirm_sale(self, *product_qtys):
        """Confirm a sale and return it with its parent, child and grandchild"""
        sale = self._create_sale(*product_qtys)
        sale.action_confirm()
        parent = self.env["mrp.production"].search(
            [("product_id", "=", self.finished.id), ("origin", "=", sale.name)]
        )
        child = self._get_children(parent)
        return sale, parent, child, self._get_children(child)

    def _get_children(self, production):
        return self.env["mrp.production"].search([("origin", "=", production.name)])

    def _create_production(self, product, **vals):
        return self.env["mrp.production"].create(
            {"product_id": product.id, "product_qty": 1.0, **vals}
        )

    def _reset_links(self, productions):
        """Leave the productions as they were before installing the module"""
        productions.write({"mrp_production_parent_id": False})
        productions.write({"sale_line_id": False})
        self.assertFalse(productions.sale_id)

    def test_sale_info_inherited_by_children(self):
        sale, parent, child, grandchild = self._confirm_sale((self.finished, 2.0))
        self.assertEqual(len(parent), 1)
        self.assertEqual(child.product_id, self.component)
        self.assertEqual(grandchild.product_id, self.subcomponent)
        self.assertEqual(child.mrp_production_parent_id, parent)
        self.assertEqual(grandchild.mrp_production_parent_id, child)
        for production in parent | child | grandchild:
            self.assertEqual(production.sale_line_id, sale.order_line)
            self.assertEqual(production.sale_id, sale)
            self.assertEqual(production.partner_id, self.partner)
            self.assertEqual(production.commitment_date, sale.commitment_date)
            self.assertEqual(production.sale_line_product_id, self.finished)
        self.assertEqual(sale.count_all_sale_productions, 3)
        action = sale.action_view_all_mrp_productions()
        self.assertEqual(
            action["domain"], [("id", "in", sale.all_sale_production_ids.ids)]
        )

    def test_create_keeps_explicit_sale_line(self):
        sale = self._create_sale((self.finished, 1.0), (self.component, 1.0))
        finished_line, component_line = sale.order_line
        parent = self._create_production(self.finished, sale_line_id=finished_line.id)
        child = self._create_production(
            self.component, origin=parent.name, sale_line_id=component_line.id
        )
        self.assertEqual(child.mrp_production_parent_id, parent)
        self.assertEqual(child.sale_line_id, component_line)

    def test_create_without_parent(self):
        production = self._create_production(self.finished, origin="No production")
        self.assertFalse(production.mrp_production_parent_id)
        self.assertFalse(production.sale_line_id)

    def test_sale_line_change_propagated(self):
        sale = self._create_sale(
            (self.finished, 1.0), (self.finished, 2.0), (self.component, 1.0)
        )
        line1, line2, component_line = sale.order_line
        parent = self._create_production(self.finished)
        child = self._create_production(self.component, origin=parent.name)
        grandchild = self._create_production(self.subcomponent, origin=child.name)
        other_child = self._create_production(
            self.component, origin=parent.name, sale_line_id=component_line.id
        )
        for sale_line in (line1, line2, line1.browse()):
            parent.sale_line_id = sale_line
            self.assertEqual(child.sale_line_id, sale_line)
            self.assertEqual(grandchild.sale_line_id, sale_line)
            self.assertEqual(grandchild.sale_id, sale_line.order_id)
            self.assertEqual(other_child.sale_line_id, component_line)

    def test_hook_sale_line_from_moves(self):
        # Same product and quantity: only the moves tell the lines apart
        sale = self._create_sale((self.finished, 1.0), (self.finished, 1.0))
        sale.action_confirm()
        parents = sale.order_line.mrp_production_ids.filtered(
            lambda production: production.product_id == self.finished
        )
        self.assertEqual(len(parents), 2)
        expected = {parent: parent.sale_line_id for parent in parents}
        self.assertEqual(len(parents.sale_line_id), 2)
        self._reset_links(sale.all_sale_production_ids)
        post_init_hook(self.env)
        for parent, sale_line in expected.items():
            self.assertEqual(parent.sale_line_id, sale_line)
            child = self._get_children(parent)
            self.assertEqual(child.mrp_production_parent_id, parent)
            self.assertEqual(child.sale_line_id, sale_line)
            self.assertEqual(self._get_children(child).sale_line_id, sale_line)

    def test_hook_sale_line_from_procurement_group(self):
        # The component is also sold, but its production belongs to the parent
        sale = self._create_sale(
            (self.finished, 1.0), (self.finished, 3.0), (self.component, 1.0)
        )
        sale.action_confirm()
        parent = sale.order_line[1].mrp_production_ids.filtered(
            lambda production: production.product_id == self.finished
        )
        child = self._get_children(parent)
        grandchild = self._get_children(child)
        productions = parent | child | grandchild
        self.assertEqual(len(productions), 3)
        self._reset_links(productions)
        dest_moves = parent.move_dest_ids | parent.move_finished_ids.move_dest_ids
        dest_moves.write({"sale_line_id": False})
        self.assertEqual(parent.procurement_group_id.sale_id, sale)
        post_init_hook(self.env)
        for production in productions:
            self.assertEqual(production.sale_line_id, sale.order_line[1])

    def test_hook_ambiguous_sale_line(self):
        sale = self._create_sale((self.finished, 1.0), (self.finished, 1.0))
        group = self.env["procurement.group"].create({"sale_id": sale.id})
        parent = self._create_production(
            self.finished, procurement_group_id=group.id, origin=sale.name
        )
        child = self._create_production(self.component, origin=parent.name)
        post_init_hook(self.env)
        self.assertFalse(parent.sale_line_id)
        self.assertFalse(child.sale_line_id)

    def test_hook_inherits_existing_sale_line(self):
        sale, parent, child, grandchild = self._confirm_sale((self.finished, 1.0))
        self._reset_links(child | grandchild)
        self.assertEqual(parent.sale_line_id, sale.order_line)
        post_init_hook(self.env)
        self.assertEqual(child.mrp_production_parent_id, parent)
        self.assertEqual(child.sale_line_id, sale.order_line)
        self.assertEqual(grandchild.sale_line_id, sale.order_line)
