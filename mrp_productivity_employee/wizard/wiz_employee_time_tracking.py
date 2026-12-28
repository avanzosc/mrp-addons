# Copyright 2026 Alfredo de la Fuente - AvanzOSC
# License AGPL-3 - See http://www.gnu.org/licenses/agpl-3.0.html
from odoo import _, fields, models


class WizEmployeeTimeTracking(models.TransientModel):
    _name = "wiz.employee.time.tracking"
    _description = "Wizard for employee time tracking"

    employee_id = fields.Many2one(
        string="Employee", comodel_name="hr.employee", required=True
    )

    def button_accept(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Time Tracking: %s") % self.employee_id.name,
            "res_model": "mrp.workcenter.productivity",
            "view_mode": "list,form",
            "views": [
                (
                    self.env.ref(
                        "mrp_productivity_employee.mrp_workcenter_productivity_time_tracking_tree_view"
                    ).id,
                    "list",
                ),
                (False, "form"),
            ],
            "domain": [
                ("employee_id", "=", self.employee_id.id),
                ("date_end", "=", False),
            ],
            "context": {"default_employee_id": self.employee_id.id},
            "target": "current",
        }
