# Copyright 2024 Alfredo de la Fuente - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
from odoo import api, fields, models


class MrpProduction(models.Model):
    _inherit = "mrp.production"

    sale_line_product_id = fields.Many2one(
        string="Sale Line Product",
        comodel_name="product.product",
        related="sale_line_id.product_id",
        store=True,
        copy=False,
    )
    mrp_production_parent_id = fields.Many2one(
        string="Production Parent",
        comodel_name="mrp.production",
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if "origin" in vals and vals.get("origin"):
                cond = [("name", "=", vals.get("origin"))]
                production_parent = self.search(cond, limit=1)
                if production_parent:
                    vals["mrp_production_parent_id"] = production_parent.id
                    if production_parent.sale_line_id and not vals.get("sale_line_id"):
                        vals["sale_line_id"] = production_parent.sale_line_id.id
        return super().create(vals_list)

    def write(self, vals):
        if "sale_line_id" not in vals:
            return super().write(vals)
        previous_sale_lines = {
            production: production.sale_line_id for production in self
        }
        res = super().write(vals)
        for production, previous_sale_line in previous_sale_lines.items():
            production._propagate_sale_line_to_children(previous_sale_line)
        return res

    def _propagate_sale_line_to_children(self, previous_sale_line):
        """Copy the sale line to the child productions.

        Children linked to a sale line other than the one their parent had are
        left untouched. Writing on the children propagates the sale line to
        their own children.
        """
        self.ensure_one()
        sale_line = self.sale_line_id
        children = self.search([("mrp_production_parent_id", "=", self.id)]).filtered(
            lambda child: child.sale_line_id != sale_line
            and (not child.sale_line_id or child.sale_line_id == previous_sale_line)
        )
        if children:
            children.write({"sale_line_id": sale_line.id})
