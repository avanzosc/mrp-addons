# Copyright 2026 Lucía Echeverría - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo import api, models


class MrpWorkcenterProductivity(models.Model):
    _inherit = "mrp.workcenter.productivity"

    @api.model_create_multi
    def create(self, vals_list):
        productivities = super().create(vals_list)
        workorders = productivities.filtered("reported_amount").workorder_id
        workorders._check_reported_quantity()
        workorders._set_reported_quantity_on_raw_moves()
        return productivities

    def write(self, vals):
        if "reported_amount" not in vals:
            return super().write(vals)
        workorders = self.filtered(
            lambda productivity: productivity.reported_amount or vals["reported_amount"]
        ).workorder_id
        res = super().write(vals)
        workorders._check_reported_quantity()
        workorders._set_reported_quantity_on_raw_moves()
        return res

    def unlink(self):
        workorders = self.filtered("reported_amount").workorder_id
        res = super().unlink()
        workorders._check_reported_quantity()
        workorders._set_reported_quantity_on_raw_moves()
        return res
