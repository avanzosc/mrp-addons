# Copyright 2026 Ane gurruchaga - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
from odoo import fields, models


class ProductCategory(models.Model):
    _inherit = "product.category"

    mrp_operation_type_id = fields.Many2one(
        "stock.picking.type",
        string="Manufacturing Operation Type",
        domain=[("code", "=", "mrp_operation")],
    )
