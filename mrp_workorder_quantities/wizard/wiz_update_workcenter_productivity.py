# Copyright 2026 Lucía Echeverría - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo import api, fields, models


class WizUpdateWorkcenterProductivity(models.TransientModel):
    _inherit = "wiz.update.workcenter.productivity"

    material_control_by_operation = fields.Boolean(
        related="workorder_id.material_control_by_operation",
    )
    previous_workorder_id = fields.Many2one(
        string="Previous Work Order",
        comodel_name="mrp.workorder",
        compute="_compute_previous_workorder_id",
    )
    previous_workorder_reported_quantity = fields.Float(
        string="Total Reported Previous WOs",
        related="previous_workorder_id.total_reported_sequence",
    )

    @api.depends("workorder_id")
    def _compute_previous_workorder_id(self):
        for wizard in self:
            wizard.previous_workorder_id = wizard.workorder_id._get_previous_workorder()
