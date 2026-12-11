# Copyright 2026 Lucía Echeverría - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import float_compare, float_is_zero, float_round


class MrpWorkorder(models.Model):
    _inherit = "mrp.workorder"

    material_control_by_operation = fields.Boolean(
        related="production_id.material_control_by_operation",
    )
    production_show_produce_all = fields.Boolean(
        related="production_id.show_produce_all",
    )
    is_last_workorder = fields.Boolean(
        string="Last Work Order",
        compute="_compute_is_last_workorder",
    )
    total_reported_sequence = fields.Float(
        string="Total Reported WOs",
        digits="Product Unit of Measure",
        compute="_compute_total_reported_sequence",
    )

    @api.depends("sequence", "production_id.workorder_ids.sequence")
    def _compute_is_last_workorder(self):
        for workorder in self:
            workorder.is_last_workorder = workorder.sequence == max(
                workorder.production_id.workorder_ids.mapped("sequence"), default=0
            )

    @api.depends(
        "sequence",
        "production_id.workorder_ids.sequence",
        "production_id.workorder_ids.total_reported_wo",
    )
    def _compute_total_reported_sequence(self):
        for workorder in self:
            workorder.total_reported_sequence = sum(
                workorder.production_id.workorder_ids.filtered_domain(
                    [("sequence", "=", workorder.sequence)]
                ).mapped("total_reported_wo")
            )

    def button_mark_production_done(self):
        self.ensure_one()
        return self.production_id.button_mark_done()

    def _check_reported_quantity(self):
        productions = self.filtered("material_control_by_operation").production_id
        closed_production = productions.filtered(
            lambda production: production.state in ("done", "cancel")
        )[:1]
        if closed_production:
            raise UserError(
                _(
                    "You cannot change the reported quantities of manufacturing "
                    "order %(production)s because it is done or cancelled.",
                    production=closed_production.display_name,
                )
            )
        for workorder in productions.workorder_ids:
            rounding = workorder.product_uom_id.rounding
            if (
                float_compare(
                    workorder.total_reported_sequence,
                    workorder.qty_producing,
                    precision_rounding=rounding,
                )
                > 0
            ):
                raise ValidationError(
                    _(
                        "The total reported in work order %(workorder)s with "
                        "sequence %(sequence)s (%(quantity)s %(unit)s) cannot be "
                        "greater than the quantity being produced "
                        "(%(qty_producing)s %(unit)s).",
                        workorder=workorder.display_name,
                        sequence=workorder.sequence,
                        quantity=workorder.total_reported_sequence,
                        qty_producing=workorder.qty_producing,
                        unit=workorder.product_uom_id.name,
                    )
                )
            previous_workorder = workorder._get_previous_workorder()
            if (
                previous_workorder
                and float_compare(
                    workorder.total_reported_sequence,
                    previous_workorder.total_reported_sequence,
                    precision_rounding=rounding,
                )
                > 0
            ):
                raise ValidationError(
                    _(
                        "The total reported in work order %(workorder)s with "
                        "sequence %(sequence)s (%(quantity)s %(unit)s) cannot be "
                        "greater than the total reported in the previous work "
                        "order %(previous_workorder)s with sequence "
                        "%(previous_sequence)s (%(previous_quantity)s %(unit)s).",
                        workorder=workorder.display_name,
                        sequence=workorder.sequence,
                        quantity=workorder.total_reported_sequence,
                        previous_workorder=previous_workorder.display_name,
                        previous_sequence=previous_workorder.sequence,
                        previous_quantity=previous_workorder.total_reported_sequence,
                        unit=workorder.product_uom_id.name,
                    )
                )

    def _get_previous_workorder(self):
        return self.production_id.workorder_ids.filtered_domain(
            [("sequence", "<", self.sequence)]
        ).sorted("total_reported_sequence")[:1]

    def _set_reported_quantity_on_raw_moves(self):
        for workorder in self.filtered("material_control_by_operation"):
            for move in workorder.move_raw_ids:
                if move._should_bypass_set_qty_producing():
                    continue
                rounding = move.product_uom.rounding
                quantity = float_round(
                    workorder.total_reported_wo * move.unit_factor,
                    precision_rounding=rounding,
                )
                move._set_quantity_done(quantity)
                move.picked = not float_is_zero(quantity, precision_rounding=rounding)
