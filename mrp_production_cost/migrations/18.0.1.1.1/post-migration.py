# Copyright 2026 AvanzOSC
# License AGPL-3 - See http://www.gnu.org/licenses/agpl-3.0.html
from odoo import SUPERUSER_ID, api

from odoo.addons.mrp_production_cost.hooks import _post_init_mrp_production_cost


def migrate(cr, version):
    """Recalculate the costs of the existing work orders and productions.

    Previous versions left them empty, or multiplied in productions with several
    components and work orders.
    """
    env = api.Environment(cr, SUPERUSER_ID, {})
    env.flush_all()
    _post_init_mrp_production_cost(env)
    env.invalidate_all()
