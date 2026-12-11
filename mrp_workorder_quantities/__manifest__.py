# Copyright 2026 Lucía Echeverría - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
{
    "name": "MRP Work Order Quantities",
    "summary": "Control component consumption by the quantities reported in "
    "work orders",
    "version": "18.0.1.0.0",
    "category": "Manufacturing/Manufacturing",
    "license": "AGPL-3",
    "author": "AvanzOSC",
    "website": "https://github.com/avanzosc/mrp-addons",
    "depends": [
        "mrp",
        "mrp_productivity_employee",
        "mrp_workorder_sequence",
    ],
    "data": [
        "security/mrp_workorder_quantities_groups.xml",
        "views/mrp_production_views.xml",
        "views/mrp_workorder_views.xml",
        "views/stock_picking_type_views.xml",
        "wizard/wiz_update_workcenter_productivity_views.xml",
    ],
    "installable": True,
}
