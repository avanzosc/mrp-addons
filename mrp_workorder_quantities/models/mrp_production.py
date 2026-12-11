# Copyright 2026 Lucía Echeverría - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError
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
    reported_quantity_complete = fields.Boolean(
        compute="_compute_reported_quantity_complete",
    )

    @api.depends("workorder_ids.is_last_workorder", "workorder_ids.total_reported_wo")
    def _compute_last_workorder_reported_quantity(self):
        for production in self:
            last_workorder = production.workorder_ids.filtered("is_last_workorder")[:1]
            production.last_workorder_reported_quantity = (
                last_workorder.total_reported_wo
            )

    @api.depends("qty_producing", "last_workorder_reported_quantity")
    def _compute_pending_producing_quantity(self):
        for production in self:
            production.pending_producing_quantity = (
                production.qty_producing - production.last_workorder_reported_quantity
            )

    @api.depends("qty_producing", "last_workorder_reported_quantity")
    def _compute_reported_quantity_complete(self):
        # Each work order cannot report more than the previous ones nor more
        # than the quantity producing, so when the last one reports the
        # quantity producing, all of them have reported it.
        for production in self:
            rounding = production.product_uom_id.rounding
            production.reported_quantity_complete = not float_is_zero(
                production.qty_producing, precision_rounding=rounding
            ) and not float_compare(
                production.last_workorder_reported_quantity,
                production.qty_producing,
                precision_rounding=rounding,
            )

    @api.depends("material_control_by_operation", "workorder_ids.state")
    @api.depends_context("uid")
    def _compute_show_produce(self):
        res = super()._compute_show_produce()
        can_produce = self._has_close_by_operation_access()
        for production in self._filter_material_control_by_operation():
            if not can_produce or not production._are_workorders_done():
                production.show_produce = False
                production.show_produce_all = False
        return res

    def write(self, vals):
        if "qty_producing" in vals:
            self._check_qty_producing_editable(vals["qty_producing"])
        res = super().write(vals)
        if "qty_producing" in vals:
            self.workorder_ids._check_reported_quantity()
        return res

    def button_mark_done(self):
        productions = self._filter_material_control_by_operation()
        productions._check_close_by_operation_access()
        productions._check_workorders_done()
        return super().button_mark_done()

    def _filter_material_control_by_operation(self):
        return self.filtered(
            lambda production: production.material_control_by_operation
            and production.workorder_ids
        )

    def _are_workorders_done(self):
        self.ensure_one()
        workorders = self.workorder_ids.filtered(
            lambda workorder: workorder.state != "cancel"
        )
        return bool(workorders) and all(
            workorder.state == "done" for workorder in workorders
        )

    def _has_close_by_operation_access(self):
        return self.env.user.has_group(
            "mrp_workorder_quantities.group_close_last_workorder"
        )

    def _check_qty_producing_editable(self, qty_producing):
        production = self._filter_material_control_by_operation().filtered(
            lambda production: production._are_workorders_done()
            and float_compare(
                production.qty_producing,
                qty_producing,
                precision_rounding=production.product_uom_id.rounding,
            )
        )[:1]
        if production:
            raise UserError(
                _(
                    "You cannot change the quantity producing of manufacturing "
                    "order %(production)s because all its work orders are "
                    "finished.",
                    production=production.display_name,
                )
            )

    def _check_close_by_operation_access(self):
        if self and not self._has_close_by_operation_access():
            raise AccessError(
                _(
                    "You are not allowed to finish the work orders or produce "
                    "manufacturing order %(production)s.",
                    production=self[:1].display_name,
                )
            )

    def _check_reported_quantity_complete(self):
        production = self.filtered(
            lambda production: not production.reported_quantity_complete
        )[:1]
        if production:
            raise UserError(
                _(
                    "The work orders of manufacturing order %(production)s cannot "
                    "be finished until all of them have reported the quantity "
                    "producing (%(quantity)s %(unit)s).",
                    production=production.display_name,
                    quantity=production.qty_producing,
                    unit=production.product_uom_id.name,
                )
            )

    def _check_workorders_done(self):
        production = self.filtered(
            lambda production: not production._are_workorders_done()
        )[:1]
        if production:
            raise UserError(
                _(
                    "Manufacturing order %(production)s cannot be produced until "
                    "all its work orders are finished.",
                    production=production.display_name,
                )
            )
