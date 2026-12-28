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
    production_reported_quantity_complete = fields.Boolean(
        related="production_id.reported_quantity_complete",
    )
    production_show_produce = fields.Boolean(
        related="production_id.show_produce",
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

    @api.depends(
        "sequence",
        "state",
        "production_id.workorder_ids.sequence",
        "production_id.workorder_ids.state",
    )
    def _compute_is_last_workorder(self):
        for workorder in self:
            active_workorders = workorder.production_id.workorder_ids.filtered(
                lambda wo: wo.state != "cancel"
            )
            workorder.is_last_workorder = (
                workorder.state != "cancel"
                and workorder.sequence
                == max(active_workorders.mapped("sequence"), default=0)
            )

    @api.depends(
        "sequence",
        "production_id.state",
        "production_id.workorder_ids.sequence",
        "production_id.workorder_ids.state",
        "production_id.workorder_ids.total_reported_wo",
        "production_id.procurement_group_id.mrp_production_ids.state",
        "production_id.procurement_group_id.mrp_production_ids.workorder_ids.sequence",
        "production_id.procurement_group_id.mrp_production_ids.workorder_ids.state",
        "production_id.procurement_group_id.mrp_production_ids.workorder_ids.total_reported_wo",
    )
    def _compute_total_reported_sequence(self):
        for workorder in self:
            production = workorder.production_id
            group_productions = production.procurement_group_id.mrp_production_ids
            workorder.total_reported_sequence = sum(
                (group_productions | production)
                .workorder_ids.filtered_domain(
                    [
                        ("sequence", "=", workorder.sequence),
                        ("state", "!=", "cancel"),
                        ("production_id.state", "!=", "cancel"),
                    ]
                )
                .mapped("total_reported_wo")
            )

    def button_mark_production_done(self):
        self.ensure_one()
        return self.production_id.button_mark_done()

    def button_finish(self):
        workorders = self
        # "Done" only opens the wizard of mrp_productivity_employee; the work order
        # is finished when the wizard calls this method again with this context.
        if self.env.context.get("from_wizard_button_finish"):
            last_productions = self.filtered(
                lambda workorder: workorder.material_control_by_operation
                and workorder.is_last_workorder
            ).production_id
            last_productions._check_close_by_operation_access()
            self.filtered(
                lambda workorder: workorder.material_control_by_operation
                and workorder.state not in ("done", "cancel")
            ).production_id._check_reported_quantity_complete()
            workorders |= last_productions.workorder_ids.filtered(
                lambda workorder: workorder.state not in ("done", "cancel")
            )
        return super(MrpWorkorder, workorders).button_finish()

    def _update_reported_quantity(self):
        self._check_reported_quantity_editable()
        self._check_reported_quantity()
        self._set_reported_quantity_on_raw_moves()

    def _check_reported_quantity_editable(self):
        closed_workorder = self.filtered(
            lambda workorder: workorder.material_control_by_operation
            and workorder.state in ("done", "cancel")
        )[:1]
        if closed_workorder:
            raise UserError(
                _(
                    "You cannot change the reported quantities of work order "
                    "%(workorder)s because it is finished or cancelled.",
                    workorder=closed_workorder.display_name,
                )
            )

    def _check_reported_quantity(self):
        productions = self.filtered("material_control_by_operation").production_id
        workorders = productions.workorder_ids.filtered(
            lambda workorder: workorder.state != "cancel"
        )
        for workorder in workorders:
            rounding = workorder.product_uom_id.rounding
            if (
                float_compare(
                    workorder.total_reported_wo,
                    workorder.production_id.qty_producing,
                    precision_rounding=rounding,
                )
                > 0
            ):
                raise ValidationError(
                    _(
                        "The total reported in work order %(workorder)s with "
                        "sequence %(sequence)s (%(quantity)s %(unit)s) cannot be "
                        "greater than the quantity producing "
                        "(%(quantity_producing)s %(unit)s).",
                        workorder=workorder.display_name,
                        sequence=workorder.sequence,
                        quantity=workorder.total_reported_wo,
                        quantity_producing=workorder.production_id.qty_producing,
                        unit=workorder.product_uom_id.name,
                    )
                )
            previous_workorder = workorder._get_previous_workorder()
            if (
                previous_workorder
                and float_compare(
                    workorder.total_reported_wo,
                    previous_workorder.total_reported_wo,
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
                        quantity=workorder.total_reported_wo,
                        previous_workorder=previous_workorder.display_name,
                        previous_sequence=previous_workorder.sequence,
                        previous_quantity=previous_workorder.total_reported_wo,
                        unit=workorder.product_uom_id.name,
                    )
                )

    def _get_previous_workorder(self):
        # The lowest one, as no work order can report more than any previous one.
        return self.production_id.workorder_ids.filtered_domain(
            [("sequence", "<", self.sequence), ("state", "!=", "cancel")]
        ).sorted("total_reported_wo")[:1]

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
