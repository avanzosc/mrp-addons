# Copyright 2026 Alfredo de la Fuente - AvanzOSC
# License AGPL-3 - See http://www.gnu.org/licenses/agpl-3.0.html
from odoo import api, fields, models


class HrAttendance(models.Model):
    _inherit = "hr.attendance"

    automatic_creation = fields.Boolean(
        readonly=True,
        copy=False,
        help="The attendance was created automatically by a work order time "
        "tracking movement.",
    )
    automatic_modification = fields.Boolean(
        readonly=True,
        copy=False,
        help="The attendance was modified automatically by a work order time "
        "tracking movement.",
    )

    @api.model_create_multi
    def create(self, vals_list):
        attendances = super().create(vals_list)
        attendances.filtered(
            lambda x: x.check_out and x.employee_id
        )._close_employee_open_productivities()
        return attendances

    def write(self, vals):
        result = super().write(vals)
        if vals.get("check_out"):
            attendances = self.filtered(lambda x: x.check_out and x.employee_id)
            attendances._close_employee_open_productivities()
        return result

    def _close_employee_open_productivities(self):
        wizard_obj = self.env["wiz.update.workcenter.productivity"].sudo()
        for attendance in self:
            productivities = (
                self.env["mrp.workcenter.productivity"]
                .sudo()
                .search(
                    [
                        ("workorder_id", "!=", False),
                        ("employee_id", "=", attendance.employee_id.id),
                        ("date_end", "=", False),
                        ("date_start", "<", attendance.check_out),
                    ]
                )
            )
            for productivity in productivities:
                wizard_model = wizard_obj.with_context(
                    default_workorder_id=productivity.workorder_id.id,
                    default_employee_id=productivity.employee_id.id,
                    default_action_type="pause",
                )
                vals = wizard_model.default_get(list(wizard_model._fields))
                vals.update(
                    {
                        "workorder_id": productivity.workorder_id.id,
                        "employee_id": productivity.employee_id.id,
                        "action_type": "pause",
                    }
                )
                wizard = wizard_model.create(vals)
                wizard.button_finish()
                productivity.date_end = attendance.check_out
