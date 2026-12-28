# Copyright 2026 Alfredo de la Fuente - AvanzOSC
# License AGPL-3 - See http://www.gnu.org/licenses/agpl-3.0.html
from odoo import models


class MrpWorkorder(models.Model):
    _inherit = "mrp.workorder"

    def button_finish(self):
        result = super().button_finish()
        self.filtered(
            lambda x: x.state == "done"
        )._close_employees_attendances_on_finish()
        return result

    def _close_employees_attendances_on_finish(self):
        employees = self.mapped("time_ids.employee_id")
        for employee in employees:
            employee.sudo()._close_attendances_from_workorder_finish()
