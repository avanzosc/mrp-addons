# Copyright 2025 Alfredo de la Fuente - AvanzOSC
# License AGPL-3 - See http://www.gnu.org/licenses/agpl-3.0.html
from odoo import _, api, fields, models


class MrpWorkcenterProductivity(models.Model):
    _inherit = "mrp.workcenter.productivity"

    employee_id = fields.Many2one(
        string="Employee", comodel_name="hr.employee", copy=False
    )
    open_hours = fields.Float(
        compute="_compute_open_hours",
        help="Current date and time minus the start date.",
    )
    reported_amount = fields.Float(
        digits="Product Unit of Measure", default=0.0, copy=False
    )

    def _compute_open_hours(self):
        for line in self:
            if line.date_start:
                hours = (
                    fields.Datetime.now() - line.date_start
                ).total_seconds() / 3600.0
            line.open_hours = hours

    def action_pause_time_tracking(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Pause Workorder"),
            "res_model": "wiz.update.workcenter.productivity",
            "view_mode": "form",
            "target": "new",
            "view_id": self.env.ref(
                "mrp_productivity_employee.wiz_update_workcenter_productivity_form_view"
            ).id,
            "context": dict(
                self.env.context,
                default_workorder_id=self.workorder_id.id,
                default_action_type="pause",
                default_employee_id=self.employee_id.id,
            ),
        }

    def action_finish_time_tracking(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Finish Workorder"),
            "res_model": "wiz.update.workcenter.productivity",
            "view_mode": "form",
            "target": "new",
            "view_id": self.env.ref(
                "mrp_productivity_employee.wiz_update_workcenter_productivity_form_view"
            ).id,
            "context": dict(
                self.env.context,
                default_workorder_id=self.workorder_id.id,
                default_action_type="finish",
                default_employee_id=self.employee_id.id,
            ),
        }

    @api.constrains("workorder_id")
    def _check_open_time_ids(self):
        if "from_wizard_button_start" not in self.env.context:
            return super()._check_open_time_ids()
        else:
            return True
