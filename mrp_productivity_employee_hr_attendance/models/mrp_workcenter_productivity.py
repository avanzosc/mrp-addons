# Copyright 2026 Alfredo de la Fuente - AvanzOSC
# License AGPL-3 - See http://www.gnu.org/licenses/agpl-3.0.html
from datetime import datetime, time, timedelta

import pytz

from odoo import api, models


class MrpWorkcenterProductivity(models.Model):
    _inherit = "mrp.workcenter.productivity"

    @api.model_create_multi
    def create(self, vals_list):
        productivities = super().create(vals_list)
        productivities.filtered(
            lambda x: x.employee_id and x.date_start
        )._check_employee_attendance()
        return productivities

    def _get_attendance_day_range(self):
        """Devuelve el inicio y fin (en UTC, naive) del día de date_start,
        calculado en la zona horaria del empleado."""
        self.ensure_one()
        tz = pytz.timezone(self.employee_id.tz or self.env.user.tz or "UTC")
        local_date = pytz.utc.localize(self.date_start).astimezone(tz).date()
        day_start = tz.localize(datetime.combine(local_date, time.min))
        day_end = day_start + timedelta(days=1)
        return (
            day_start.astimezone(pytz.utc).replace(tzinfo=None),
            day_end.astimezone(pytz.utc).replace(tzinfo=None),
        )

    def _check_employee_attendance(self):
        attendance_obj = self.env["hr.attendance"].sudo()
        for productivity in self:
            employee = productivity.employee_id.sudo()
            day_start, day_end = productivity._get_attendance_day_range()
            # Se cierran las asistencias abiertas de días anteriores con la
            # hora de fin del horario del contrato.
            employee._close_open_attendances_with_schedule(before=day_start)
            today_attendance = attendance_obj.search(
                [
                    ("employee_id", "=", employee.id),
                    ("check_in", ">=", day_start),
                    ("check_in", "<", day_end),
                ],
                limit=1,
            )
            if today_attendance:
                continue
            # Odoo solo permite una asistencia abierta por empleado: si queda
            # una abierta (su horario no tiene horas ese día), no se crea otra.
            open_attendance = attendance_obj.search(
                [("employee_id", "=", employee.id), ("check_out", "=", False)],
                limit=1,
            )
            if open_attendance:
                continue
            attendance_obj.create(productivity._prepare_hr_attendance_vals())

    def _prepare_hr_attendance_vals(self):
        self.ensure_one()
        return {
            "employee_id": self.employee_id.id,
            "check_in": self.date_start,
            "automatic_creation": True,
        }
