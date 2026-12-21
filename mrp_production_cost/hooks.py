import logging

from odoo.tools.sql import column_exists, create_column

_logger = logging.getLogger(__name__)

# The column types must match the ones Odoo expects for each field: "numeric" for
# Float fields with digits and "double precision" for Float fields without digits.
# Otherwise, Odoo converts the columns and PostgreSQL rewrites the whole table.
COLUMNS = {
    "mrp_workorder": {
        "workorder_cost_estimated": "double precision",
        "workorder_cost_real": "double precision",
    },
    "mrp_production": {
        "cost_material_to_consume": "double precision",
        "cost_material_consumed": "double precision",
        "cost_workorder_estimated": "double precision",
        "cost_workorder_real": "double precision",
        "cost_manufacturing_estimated": "double precision",
        "cost_manufacturing_real": "double precision",
        "price_unit_cost": "numeric",
    },
}


def _pre_init_mrp_production_cost(env):
    _logger.info("Starting pre-init for mrp_production_cost module...")

    for table, columns in COLUMNS.items():
        _logger.info("Adding cost columns to %s...", table)
        for column, column_type in columns.items():
            if not column_exists(env.cr, table, column):
                create_column(env.cr, table, column, column_type)

    _logger.info("Pre-init for mrp_production_cost module completed successfully.")
