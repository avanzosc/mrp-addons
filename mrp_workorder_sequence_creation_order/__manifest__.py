# Copyright 2026 Lucía Echeverría - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
{
    "name": "MRP Work Order Sequence Creation Order",
    "summary": "Set the sequence of the existing work orders by their creation "
    "order",
    "version": "18.0.1.0.0",
    "category": "Manufacturing/Manufacturing",
    "license": "AGPL-3",
    "author": "AvanzOSC",
    "website": "https://github.com/avanzosc/mrp-addons",
    "depends": [
        "mrp_workorder_sequence",
    ],
    "post_init_hook": "_set_workorder_sequence_by_creation_order",
    "installable": True,
}
