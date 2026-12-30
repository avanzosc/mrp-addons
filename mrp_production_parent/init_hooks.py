# Copyright 2025 Alfredo de la Fuente - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

import logging

from odoo.tools import float_compare
from odoo.tools.sql import column_exists

_logger = logging.getLogger(__name__)


def pre_init_hook(env):
    _logger.info(
        "Pre-creating column mrp_production_parent_id for table mrp_production"
    )
    if not column_exists(env.cr, "mrp_production", "mrp_production_parent_id"):
        env.cr.execute(
            """
            ALTER TABLE mrp_production
            ADD COLUMN mrp_production_parent_id float;
            COMMENT ON COLUMN mrp_production.mrp_production_parent_id
            IS 'Production Parent';
            """
        )


def _get_production_sale_line(production):
    """Find the sale line of an existing production, if it is unambiguous."""
    dest_moves = production.move_dest_ids | production.move_finished_ids.move_dest_ids
    sale_line = dest_moves.sale_line_id
    if sale_line:
        return sale_line if len(sale_line) == 1 else sale_line.browse()
    if production.mrp_production_parent_id:
        # The sale line is inherited from the parent. The procurement group is
        # not checked, as the component could also be sold in the same order.
        return sale_line
    sale_lines = production.procurement_group_id.sale_id.order_line.filtered(
        lambda line: line.product_id == production.product_id
    )
    if len(sale_lines) > 1:
        sale_lines = sale_lines.filtered(
            lambda line: float_compare(
                line.product_uom._compute_quantity(
                    line.product_uom_qty, production.product_uom_id
                ),
                production.product_qty,
                precision_rounding=production.product_uom_id.rounding,
            )
            == 0
        )
    return sale_lines if len(sale_lines) == 1 else sale_lines.browse()


def post_init_hook(env):
    production_model = env["mrp.production"]
    productions = production_model.search([("origin", "!=", False)], order="id asc")
    _logger.info("Force-compute Production Parent on %s productions", len(productions))
    for production in productions:
        cond = [("name", "=", production.origin)]
        production_parent = production_model.search(cond, limit=1)
        if production_parent:
            production.mrp_production_parent_id = production_parent
    # Writing the sale line on a production also propagates it to its children
    productions = production_model.search([("sale_line_id", "=", False)], order="id")
    _logger.info("Search the sale line of %s productions", len(productions))
    for production in productions:
        if production.sale_line_id:
            # Already propagated from its parent
            continue
        sale_line = (
            _get_production_sale_line(production)
            or production.mrp_production_parent_id.sale_line_id
        )
        if sale_line:
            production.sale_line_id = sale_line
