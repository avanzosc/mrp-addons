# Copyright 2026 AvanzOSC - Lucía Echeverría
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
from odoo import fields, models


class StockPickingType(models.Model):
    _inherit = "stock.picking.type"

    show_finished_moves = fields.Boolean(
        string="Finished Moves",
        help="If checked, manufacturing orders of this operation type manage "
        "their finished product lines from the Finished Moves tab. If "
        "unchecked, they work as standard Odoo.",
    )
