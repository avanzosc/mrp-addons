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


def install_mrp_workorder__workorder_cost_estimated(env):
    _logger.info("Populating workorder_cost_estimated in mrp_workorder...")
    env.cr.execute(
        """
        UPDATE mrp_workorder
        SET workorder_cost_estimated = costs_hour * (duration_expected / 60.0)
        WHERE costs_hour IS NOT NULL
          AND duration_expected IS NOT NULL;
        """
    )
    _logger.info("workorder_cost_estimated populated successfully.")


def install_mrp_workorder__workorder_cost_real(env):
    _logger.info("Populating workorder_cost_real in mrp_workorder...")
    env.cr.execute(
        """
        UPDATE mrp_workorder
        SET workorder_cost_real = costs_hour * (duration / 60.0)
        WHERE costs_hour IS NOT NULL
          AND duration IS NOT NULL;
        """
    )
    _logger.info("workorder_cost_real populated successfully.")


def install_mrp_production_cost_fields(env):
    _logger.info("Updating mrp_production records with computed costs...")
    # Raw moves and work orders are aggregated separately: joining both tables in
    # the same query would multiply the costs of each one by the rows of the other.
    env.cr.execute(
        """
        WITH material AS (
            SELECT
                raw_material_production_id AS production_id,
                SUM(estimated_cost) AS estimated,
                SUM(cost) AS real
            FROM stock_move
            WHERE raw_material_production_id IS NOT NULL
            GROUP BY raw_material_production_id
        ),
        workorder AS (
            SELECT
                production_id,
                SUM(workorder_cost_estimated) AS estimated,
                SUM(workorder_cost_real) AS real
            FROM mrp_workorder
            GROUP BY production_id
        ),
        total AS (
            SELECT
                mp.id AS production_id,
                COALESCE(material.estimated, 0) AS material_estimated,
                COALESCE(material.real, 0) AS material_real,
                COALESCE(workorder.estimated, 0) AS workorder_estimated,
                COALESCE(workorder.real, 0) AS workorder_real
            FROM mrp_production mp
            LEFT JOIN material ON material.production_id = mp.id
            LEFT JOIN workorder ON workorder.production_id = mp.id
        )
        UPDATE mrp_production mp
        SET
            cost_material_to_consume = total.material_estimated,
            cost_material_consumed = total.material_real,
            cost_workorder_estimated = total.workorder_estimated,
            cost_workorder_real = total.workorder_real,
            cost_manufacturing_estimated = (
                total.material_estimated + total.workorder_estimated),
            cost_manufacturing_real = total.material_real + total.workorder_real,
            price_unit_cost = CASE
                WHEN mp.qty_producing > 0
                THEN (total.material_real + total.workorder_real) / mp.qty_producing
                ELSE 0
            END
        FROM total
        WHERE mp.id = total.production_id;
        """
    )
    _logger.info("mrp_production cost fields updated successfully.")


def _pre_init_mrp_production_cost(env):
    _logger.info("Starting pre-init for mrp_production_cost module...")

    for table, columns in COLUMNS.items():
        _logger.info("Adding cost columns to %s...", table)
        for column, column_type in columns.items():
            if not column_exists(env.cr, table, column):
                create_column(env.cr, table, column, column_type)

    _logger.info("Pre-init for mrp_production_cost module completed successfully.")


def _post_init_mrp_production_cost(env):
    _logger.info("mrp_production_cost: Starting post-init hook")

    install_mrp_workorder__workorder_cost_estimated(env)
    install_mrp_workorder__workorder_cost_real(env)
    install_mrp_production_cost_fields(env)

    _logger.info("mrp_production_cost: Post-init hook completed")
