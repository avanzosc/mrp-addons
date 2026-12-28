# Copyright 2026 Alfredo de la Fuente - AvanzOSC
# License AGPL-3 - See http://www.gnu.org/licenses/agpl-3.0.html
from datetime import datetime, time, timedelta

import pytz

from odoo import fields, models


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    def _get_attendance_tz(self):
        self.ensure_one()
        return pytz.timezone(self.tz or self.env.user.tz or "UTC")

    def _get_today_attendance_range(self):
        """Inicio y fin (UTC, naive) del día de hoy en la zona horaria del
        empleado."""
        self.ensure_one()
        tz = self._get_attendance_tz()
        today = pytz.utc.localize(fields.Datetime.now()).astimezone(tz).date()
        day_start = tz.localize(datetime.combine(today, time.min))
        day_end = day_start + timedelta(days=1)
        return (
            day_start.astimezone(pytz.utc).replace(tzinfo=None),
            day_end.astimezone(pytz.utc).replace(tzinfo=None),
        )

    def _close_attendances_from_workorder_finish(self):
        self.ensure_one()
        attendance_obj = self.env["hr.attendance"]
        # Se cierran primero las asistencias abiertas, porque Odoo no permite
        # crear una asistencia nueva si el empleado tiene otra sin salida.
        self._close_open_attendances_with_schedule()
        day_start, day_end = self._get_today_attendance_range()
        today_attendance = attendance_obj.search(
            [
                ("employee_id", "=", self.id),
                ("check_in", ">=", day_start),
                ("check_in", "<", day_end),
            ],
            limit=1,
        )
        open_attendance = attendance_obj.search(
            [("employee_id", "=", self.id), ("check_out", "=", False)], limit=1
        )
        if not today_attendance and not open_attendance:
            attendance_obj.create(
                {
                    "employee_id": self.id,
                    "check_in": fields.Datetime.now(),
                    "automatic_creation": True,
                }
            )
            self._close_open_attendances_with_schedule()

    def _close_open_attendances_with_schedule(self, before=False):
        """Cierra las asistencias abiertas del empleado con la hora de fin de
        su horario. Con before, solo las de check_in anterior a esa fecha."""
        self.ensure_one()
        domain = [("employee_id", "=", self.id), ("check_out", "=", False)]
        if before:
            domain.append(("check_in", "<", before))
        attendances = self.env["hr.attendance"].search(domain)
        for attendance in attendances:
            check_out = self._get_schedule_check_out(attendance.check_in)
            if check_out:
                attendance.write(
                    {
                        "check_out": max(check_out, attendance.check_in),
                        "automatic_modification": True,
                    }
                )

    def _get_schedule_calendar(self):
        self.ensure_one()
        return self.contract_id.resource_calendar_id or self.resource_calendar_id

    def _get_schedule_check_out(self, check_in):
        """Fecha de check_in con la mayor hora "Trabajar hasta" del horario del
        contrato para el día de la semana de check_in. Devuelve UTC naive, o
        False si el horario no tiene horas para ese día."""
        self.ensure_one()
        calendar = self._get_schedule_calendar()
        if not calendar:
            return False
        tz = pytz.timezone(calendar.tz or self.tz or self.env.user.tz or "UTC")
        local_check_in = pytz.utc.localize(check_in).astimezone(tz)
        check_in_date = local_check_in.date()
        lines = calendar.attendance_ids.filtered(
            lambda x: not x.display_type
            and x.dayofweek == str(check_in_date.weekday())
            and (not x.date_from or x.date_from <= check_in_date)
            and (not x.date_to or x.date_to >= check_in_date)
        )
        if not lines:
            return False
        hour_to = max(lines.mapped("hour_to"))
        local_check_out = tz.localize(datetime.combine(check_in_date, time.min))
        local_check_out += timedelta(hours=hour_to)
        return local_check_out.astimezone(pytz.utc).replace(tzinfo=None)
