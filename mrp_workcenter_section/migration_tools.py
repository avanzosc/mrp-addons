"""Helpers shared by the one-time migration scripts."""

from odoo.fields import Command


def create_workcenter_from(old_workcenter, name, section_id):
    """Create a center with the settings of the original one.

    ``copy`` keeps costs, times, capacities, calendar and company.
    The alternatives are not kept: they point to centers to be archived.
    """
    return old_workcenter.copy(
        {
            "name": name,
            "section_id": section_id,
            # Related field: copy would reset it to its default.
            "time_efficiency": old_workcenter.time_efficiency,
            "alternative_workcenter_ids": [Command.clear()],
        }
    )


def sync_workcenter_change(records, workcenter):
    """Bring the ORM in line with a ``workcenter_id`` changed through SQL.

    ``records`` are operations or work orders. For work orders, the expected
    duration is kept as is, and the calendar booking follows the new center.
    """
    env = records.env
    records.invalidate_recordset(["workcenter_id"])
    if records._name == "mrp.workorder":
        duration_field = records._fields["duration_expected"]
        with env.protecting([duration_field], records):
            records.modified(["workcenter_id"])
        # Same as the core does in mrp.workorder write().
        if records.leave_id:
            records.leave_id.write({"resource_id": workcenter.resource_id.id})
    else:
        records.modified(["workcenter_id"])
    # No commit: everything stays in the installation transaction.
    env.flush_all()
    env.invalidate_all(flush=False)
