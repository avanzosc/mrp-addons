# Copyright 2026 Ane Gurruchaga - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from datetime import datetime

from odoo import api, fields, models


class MrpProduction(models.Model):
    _inherit = "mrp.production"

    manual_start_date = fields.Date(
        string="Manual Start",
        copy=False,
    )

    @api.onchange("manual_start_date")
    def _onchange_manual_start_date(self):
        for production in self.filtered("manual_start_date"):
            production.date_start = datetime.combine(
                production.manual_start_date,
                production.date_start.time(),
            )
