# Copyright 2026 Ane Gurruchaga - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
from odoo import api, models


class MrpProduction(models.Model):
    _inherit = "mrp.production"

    @api.depends(
        "company_id",
        "bom_id",
        "bom_id.product_tmpl_id.categ_id.mrp_operation_type_id",
    )
    def _compute_picking_type_id(self):
        result = super()._compute_picking_type_id()
        for production in self:
            category_operation_type = (
                production.bom_id.product_tmpl_id.categ_id.mrp_operation_type_id
                if production.bom_id
                else False
            )
            if (
                production.bom_id
                and not production.bom_id.picking_type_id
                and category_operation_type
                and category_operation_type.company_id == production.company_id
            ):
                production.picking_type_id = category_operation_type
        return result
