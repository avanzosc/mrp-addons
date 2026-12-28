# Copyright 2026 Lucía Echeverría - AvanzOSC
# License AGPL-3 - See http://www.gnu.org/licenses/agpl-3.0.html
from odoo import api, fields, models


class MrpProduction(models.Model):
    _inherit = "mrp.production"

    workorder_time_ids = fields.One2many(
        comodel_name="mrp.workcenter.productivity",
        string="Time Tracking",
        compute="_compute_workorder_time_ids",
    )

    @api.depends("workorder_ids.time_ids.date_start")
    def _compute_workorder_time_ids(self):
        for production in self:
            times = self.env["mrp.workcenter.productivity"]
            # Same work order sequence as in the "Work Orders" tab
            for workorder in production.workorder_ids:
                times |= workorder.time_ids.sorted("date_start")
            production.workorder_time_ids = times
