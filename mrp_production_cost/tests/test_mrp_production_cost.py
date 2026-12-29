# Copyright 2024 Alfredo de la Fuente - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from unittest.mock import patch

from odoo.tests import Form, TransactionCase, new_test_user, tagged
from odoo.tools import SQL

from odoo.addons.mrp_production_cost import hooks


@tagged("post_install", "-at_install")
class TestMrpProductionCost(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.warehouse = cls.env["stock.warehouse"].search([], limit=1)
        cls.location = cls.warehouse.lot_stock_id
        cls.workcenter = cls.env["mrp.workcenter"].create(
            {
                "name": "Test Workcenter",
                "time_start": 0,
                "time_stop": 0,
                "time_efficiency": 100.0,
            }
        )
        cls.component_a = cls.env["product.product"].create(
            {
                "name": "Component A",
                "type": "consu",
                "is_storable": True,
                "standard_price": 10.0,
            }
        )
        cls.component_b = cls.env["product.product"].create(
            {
                "name": "Component B",
                "type": "consu",
                "is_storable": True,
                "standard_price": 5.0,
            }
        )
        cls.finished_product = cls.env["product.product"].create(
            {
                "name": "Finished Product",
                "type": "consu",
                "standard_price": 0.0,
            }
        )
        cls.bom = cls.env["mrp.bom"].create(
            {
                "product_id": cls.finished_product.id,
                "product_tmpl_id": cls.finished_product.product_tmpl_id.id,
                "product_qty": 1.0,
                "type": "normal",
                "consumption": "flexible",
                "operation_ids": [
                    (
                        0,
                        0,
                        {
                            "name": "Assembly Operation",
                            "workcenter_id": cls.workcenter.id,
                            "time_cycle_manual": 30.0,
                            "sequence": 1,
                        },
                    )
                ],
                "bom_line_ids": [
                    (
                        0,
                        0,
                        {
                            "product_id": cls.component_a.id,
                            "product_qty": 2.0,
                        },
                    ),
                    (
                        0,
                        0,
                        {
                            "product_id": cls.component_b.id,
                            "product_qty": 3.0,
                        },
                    ),
                ],
            }
        )
        cls.env["stock.quant"].create(
            {
                "location_id": cls.location.id,
                "product_id": cls.component_a.id,
                "inventory_quantity": 100.0,
            }
        ).action_apply_inventory()
        cls.env["stock.quant"].create(
            {
                "location_id": cls.location.id,
                "product_id": cls.component_b.id,
                "inventory_quantity": 100.0,
            }
        ).action_apply_inventory()

    def _create_mo(self, qty=1.0):
        mo_form = Form(self.env["mrp.production"])
        mo_form.product_id = self.finished_product
        mo_form.bom_id = self.bom
        mo_form.product_qty = qty
        mo = mo_form.save()
        return mo

    def test_stock_move_material_cost_to_consume(self):
        mo = self._create_mo(qty=5.0)
        mo.action_confirm()
        for move in mo.move_raw_ids:
            self.assertEqual(move.product_uom_qty, move.product_uom_qty)
            self.assertIsInstance(move.material_cost_to_consume, float)

    def test_stock_move_material_cost_consumed(self):
        mo = self._create_mo(qty=5.0)
        mo.action_confirm()
        for move in mo.move_raw_ids:
            self.assertIsInstance(move.material_cost_consumed, float)

    def test_workorder_cost_estimated(self):
        mo = self._create_mo(qty=1.0)
        mo.action_confirm()
        self.assertTrue(mo.workorder_ids)
        for wo in mo.workorder_ids:
            expected = wo.costs_hour * (wo.duration_expected / 60)
            self.assertEqual(wo.workorder_cost_estimated, expected)

    def test_workorder_cost_real(self):
        mo = self._create_mo(qty=1.0)
        mo.action_confirm()
        self.assertTrue(mo.workorder_ids)
        for wo in mo.workorder_ids:
            wo.duration = 60.0
            expected = wo.costs_hour * (wo.duration / 60)
            self.assertEqual(wo.workorder_cost_real, expected)

    def test_production_cost_material_to_consume(self):
        mo = self._create_mo(qty=5.0)
        mo.action_confirm()
        total = sum(mo.move_raw_ids.mapped("material_cost_to_consume"))
        self.assertEqual(mo.cost_material_to_consume, total)

    def test_production_cost_material_consumed(self):
        mo = self._create_mo(qty=5.0)
        mo.action_confirm()
        total = sum(mo.move_raw_ids.mapped("material_cost_consumed"))
        self.assertEqual(mo.cost_material_consumed, total)

    def test_production_cost_workorder_estimated(self):
        mo = self._create_mo(qty=1.0)
        mo.action_confirm()
        total = sum(mo.workorder_ids.mapped("workorder_cost_estimated"))
        self.assertEqual(mo.cost_workorder_estimated, total)

    def test_production_cost_workorder_real(self):
        mo = self._create_mo(qty=1.0)
        mo.action_confirm()
        for wo in mo.workorder_ids:
            wo.duration = 60.0
        total = sum(mo.workorder_ids.mapped("workorder_cost_real"))
        self.assertEqual(mo.cost_workorder_real, total)

    def test_production_cost_manufacturing_estimated(self):
        mo = self._create_mo(qty=5.0)
        mo.action_confirm()
        expected = mo.cost_material_to_consume + mo.cost_workorder_estimated
        self.assertEqual(mo.cost_manufacturing_estimated, expected)

    def test_production_cost_manufacturing_real(self):
        mo = self._create_mo(qty=5.0)
        mo.action_confirm()
        for wo in mo.workorder_ids:
            wo.duration = 60.0
        expected = mo.cost_material_consumed + mo.cost_workorder_real
        self.assertEqual(mo.cost_manufacturing_real, expected)

    def test_production_price_unit_cost(self):
        mo = self._create_mo(qty=5.0)
        mo.action_confirm()
        for wo in mo.workorder_ids:
            wo.duration = 60.0
        if mo.cost_manufacturing_real and mo.qty_producing:
            expected = mo.cost_manufacturing_real / mo.qty_producing
            self.assertEqual(mo.price_unit_cost, expected)

    def test_done_propagates_cost_to_finished_move(self):
        mo = self._create_mo(qty=5.0)
        mo.action_confirm()
        for wo in mo.workorder_ids:
            wo.duration = 60.0
        mo.qty_producing = 5.0
        mo.button_mark_done()
        self.assertEqual(mo.state, "done")
        for move in mo.move_finished_ids:
            if move.quantity > 0:
                expected_cost = mo.cost_material_consumed + mo.cost_workorder_real
                self.assertEqual(move.price_unit_cost, expected_cost / move.quantity)

    def test_done_propagates_cost_to_lot(self):
        mo = self._create_mo(qty=5.0)
        mo.action_confirm()
        for wo in mo.workorder_ids:
            wo.duration = 60.0
        mo.qty_producing = 5.0
        mo.button_mark_done()
        self.assertEqual(mo.state, "done")
        if mo.lot_producing_id:
            expected_cost = mo.cost_material_consumed + mo.cost_workorder_real
            expected_unit = expected_cost / mo.qty_producing if mo.qty_producing else 0
            self.assertEqual(mo.lot_producing_id.purchase_price, expected_unit)

    def _create_tracked_mo(self, component_cost=10.0, costs_hour=60.0):
        """MO of 5 units with one component (2 per unit) and one operation"""
        self.workcenter.costs_hour = costs_hour
        self.component_a.standard_price = component_cost
        product = self.env["product.product"].create(
            {
                "name": "Finished Product With Lot",
                "type": "consu",
                "is_storable": True,
                "tracking": "lot",
            }
        )
        bom = self.env["mrp.bom"].create(
            {
                "product_id": product.id,
                "product_tmpl_id": product.product_tmpl_id.id,
                "product_qty": 1.0,
                "type": "normal",
                "consumption": "flexible",
                "operation_ids": [
                    (
                        0,
                        0,
                        {
                            "name": "Assembly Operation",
                            "workcenter_id": self.workcenter.id,
                            "time_cycle_manual": 30.0,
                        },
                    )
                ],
                "bom_line_ids": [
                    (
                        0,
                        0,
                        {"product_id": self.component_a.id, "product_qty": 2.0},
                    )
                ],
            }
        )
        mo = self.env["mrp.production"].create(
            {"product_id": product.id, "bom_id": bom.id, "product_qty": 5.0}
        )
        mo.action_confirm()
        mo.lot_producing_id = self.env["stock.lot"].create(
            {"name": "LOT-MRP-COST", "product_id": product.id}
        )
        return mo

    def _finish_mo(self, mo):
        mo.workorder_ids.duration = 60.0
        mo.qty_producing = mo.product_qty
        mo.button_mark_done()
        self.assertEqual(mo.state, "done")

    def _create_cost_users(self):
        context = {"no_reset_password": True}
        user = new_test_user(
            self.env,
            login="mrp_no_cost",
            groups="mrp.group_mrp_manager",
            context=context,
        )
        cost_user = new_test_user(
            self.env,
            login="mrp_with_cost",
            groups="mrp.group_mrp_manager,product_cost_security.group_product_cost",
            context=context,
        )
        self.assertFalse(user.has_group("product_cost_security.group_product_cost"))
        return user, cost_user

    def test_done_updates_lot_and_finished_move_cost(self):
        mo = self._create_tracked_mo()
        self._finish_mo(mo)
        # Material: 5 * 2 * 10 = 100. Work: 1 hour * 60 = 60.
        self.assertAlmostEqual(mo.cost_material_consumed, 100.0)
        self.assertAlmostEqual(mo.cost_workorder_real, 60.0)
        self.assertAlmostEqual(mo.cost_manufacturing_real, 160.0)
        self.assertAlmostEqual(mo.price_unit_cost, 32.0)
        self.assertAlmostEqual(mo.move_finished_ids.price_unit_cost, 32.0)
        self.assertAlmostEqual(mo.lot_producing_id.purchase_price, 32.0)

    def test_done_without_cost(self):
        mo = self._create_tracked_mo(component_cost=0.0, costs_hour=0.0)
        mo.lot_producing_id.purchase_price = 7.0
        self._finish_mo(mo)
        self.assertEqual(mo.cost_manufacturing_real, 0.0)
        self.assertEqual(mo.lot_producing_id.purchase_price, 0.0)

    def test_finished_move_without_quantity(self):
        mo = self._create_tracked_mo()
        mo.workorder_ids.write({"costs_hour": 60.0, "duration": 60.0})
        self.assertAlmostEqual(mo.cost_workorder_real, 60.0)
        mo.move_finished_ids.quantity = 0.0
        mo._update_finished_move_cost_and_lot()
        self.assertEqual(mo.move_finished_ids.price_unit_cost, 0.0)
        self.assertEqual(mo.lot_producing_id.purchase_price, 0.0)

    def test_bom_report_costs_by_group(self):
        user, cost_user = self._create_cost_users()
        report = self.env["report.mrp.report_bom_structure"]
        for report_user, expected in ((user, False), (cost_user, True)):
            with self.subTest(user=report_user.login):
                user_report = report.with_user(report_user)
                data = user_report._get_report_data(self.bom.id)
                self.assertEqual(data["lines"]["show_costs"], expected)
                doc = user_report._get_pdf_doc(self.bom.id, {}, 1.0)
                self.assertEqual(doc["show_costs"], expected)
                doc = user_report._get_pdf_doc(self.bom.id, {"costs": "false"}, 1.0)
                self.assertFalse(doc["show_costs"])

    def test_mo_overview_report_costs_by_group(self):
        mo = self._create_mo(qty=5.0)
        mo.action_confirm()
        user, cost_user = self._create_cost_users()
        report = self.env["report.mrp.report_mo_overview"]
        options = {"moCosts": "1", "realCosts": "1", "bomCosts": "1", "unitCosts": "1"}
        for report_user, expected in ((user, False), (cost_user, True)):
            with self.subTest(user=report_user.login):
                values = report.with_user(report_user)._get_report_values(
                    mo.ids, options
                )
                doc = values["docs"][0]
                for key in (
                    "show_costs",
                    "show_mo_costs",
                    "show_real_costs",
                    "show_bom_costs",
                    "show_unit_costs",
                ):
                    self.assertEqual(doc[key], expected, key)

    def test_pre_init_hook(self):
        expected = {
            ("stock_move", "material_cost_to_consume"),
            ("stock_move", "material_cost_consumed"),
            ("mrp_workorder", "workorder_cost_estimated"),
            ("mrp_workorder", "workorder_cost_real"),
            ("mrp_production", "cost_material_to_consume"),
            ("mrp_production", "cost_material_consumed"),
            ("mrp_production", "cost_workorder_estimated"),
            ("mrp_production", "cost_workorder_real"),
            ("mrp_production", "cost_manufacturing_estimated"),
            ("mrp_production", "cost_manufacturing_real"),
            ("mrp_production", "price_unit_cost"),
        }
        # Mocked to avoid altering the tables of the database under test.
        with (
            patch.object(hooks, "column_exists", return_value=False),
            patch.object(hooks, "create_column") as create_column,
        ):
            hooks._pre_init_mrp_production_cost(self.env)
        created = [call.args[1:3] for call in create_column.call_args_list]
        self.assertEqual(len(created), len(expected))
        self.assertEqual(set(created), expected)
        with (
            patch.object(hooks, "column_exists", return_value=True),
            patch.object(hooks, "create_column") as create_column,
        ):
            hooks._pre_init_mrp_production_cost(self.env)
        create_column.assert_not_called()

    def test_post_init_hook(self):
        mo = self._create_tracked_mo()
        self._finish_mo(mo)
        fields_by_record = [
            (
                mo.move_raw_ids,
                ["material_cost_to_consume", "material_cost_consumed"],
            ),
            (mo.workorder_ids, ["workorder_cost_estimated", "workorder_cost_real"]),
            (
                mo,
                [
                    "cost_material_to_consume",
                    "cost_material_consumed",
                    "cost_workorder_estimated",
                    "cost_workorder_real",
                    "cost_manufacturing_estimated",
                    "cost_manufacturing_real",
                    "price_unit_cost",
                ],
            ),
        ]
        expected = {}
        for record, field_names in fields_by_record:
            self.assertEqual(len(record), 1)
            for field_name in field_names:
                expected[record, field_name] = record[field_name]
                self.assertTrue(record[field_name], field_name)
        self.env.flush_all()
        for record, field_names in fields_by_record:
            for field_name in field_names:
                self.env.cr.execute(
                    SQL(
                        "UPDATE %s SET %s = 0 WHERE id = %s",
                        SQL.identifier(record._table),
                        SQL.identifier(field_name),
                        record.id,
                    )
                )
        self.env.invalidate_all()
        hooks._post_init_mrp_production_cost(self.env)
        self.env.invalidate_all()
        for (record, field_name), value in expected.items():
            self.assertAlmostEqual(record[field_name], value, 2, field_name)
