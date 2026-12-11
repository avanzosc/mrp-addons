# Copyright 2026 Lucía Echeverría - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools import float_compare, float_is_zero


class MrpProduction(models.Model):
    _inherit = "mrp.production"

    material_control_by_operation = fields.Boolean(
        related="picking_type_id.material_control_by_operation",
    )
    last_workorder_reported_quantity = fields.Float(
        string="Last WO Reported Quantity",
        digits="Product Unit of Measure",
        compute="_compute_last_workorder_reported_quantity",
    )
    pending_producing_quantity = fields.Float(
        digits="Product Unit of Measure",
        compute="_compute_pending_producing_quantity",
    )

    @api.depends(
        "workorder_ids.is_last_workorder", "workorder_ids.total_reported_sequence"
    )
    def _compute_last_workorder_reported_quantity(self):
        for production in self:
            last_workorder = production.workorder_ids.filtered("is_last_workorder")[:1]
            production.last_workorder_reported_quantity = (
                last_workorder.total_reported_sequence
            )

    @api.depends("qty_producing", "last_workorder_reported_quantity")
    def _compute_pending_producing_quantity(self):
        for production in self:
            production.pending_producing_quantity = (
                production.qty_producing - production.last_workorder_reported_quantity
            )

    @api.depends("material_control_by_operation", "last_workorder_reported_quantity")
    def _compute_show_produce(self):
        res = super()._compute_show_produce()
        for production in self._filter_material_control_by_operation():
            state_ok = production.state in ("confirmed", "progress", "to_close")
            has_reported_quantity = not float_is_zero(
                production.last_workorder_reported_quantity,
                precision_rounding=production.product_uom_id.rounding,
            )
            production.show_produce = False
            production.show_produce_all = state_ok and has_reported_quantity
        return res

    def write(self, vals):
        quantity_fields = {"product_qty", "qty_producing"} & vals.keys()
        if not quantity_fields or self.env.context.get(
            "skip_material_control_quantity_check"
        ):
            return super().write(vals)
        productions = self._filter_material_control_by_operation().filtered(
            lambda production: production.state not in ("done", "cancel")
        )
        for production in productions:
            finished_workorder = production.workorder_ids.filtered(
                lambda workorder: workorder.state == "done"
            )[:1]
            if not finished_workorder:
                continue
            rounding = production.product_uom_id.rounding
            if any(
                float_compare(
                    vals[field_name],
                    production[field_name],
                    precision_rounding=rounding,
                )
                != 0
                for field_name in quantity_fields
            ):
                raise UserError(
                    _(
                        "You cannot change the quantity being produced or the "
                        "quantity to produce of manufacturing order "
                        "%(production)s because work order %(workorder)s is "
                        "finished.",
                        production=production.display_name,
                        workorder=finished_workorder.display_name,
                    )
                )
        res = super().write(vals)
        if "qty_producing" in vals:
            productions.workorder_ids._check_reported_quantity()
        return res

    def button_mark_done(self):
        productions = self.with_context(skip_material_control_quantity_check=True)
        productions_to_adjust = (
            productions._filter_material_control_by_operation().filtered(
                lambda production: not float_is_zero(
                    production.last_workorder_reported_quantity,
                    precision_rounding=production.product_uom_id.rounding,
                )
            )
        )
        for production in productions_to_adjust:
            reported_quantity = production.last_workorder_reported_quantity
            if (
                float_compare(
                    production.qty_producing,
                    reported_quantity,
                    precision_rounding=production.product_uom_id.rounding,
                )
                != 0
            ):
                production.qty_producing = reported_quantity
                production._set_qty_producing(False)
            production.workorder_ids.qty_produced = reported_quantity
        res = super(MrpProduction, productions).button_mark_done()
        done_productions = productions_to_adjust.filtered(
            lambda production: production.state == "done"
        )
        for workorder in done_productions.workorder_ids:
            workorder.qty_produced = workorder.total_reported_wo
        return res

    def _filter_material_control_by_operation(self):
        return self.filtered(
            lambda production: production.material_control_by_operation
            and production.workorder_ids
        )
