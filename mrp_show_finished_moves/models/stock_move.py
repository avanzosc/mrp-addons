# Copyright 2025 Lucía Echeverría - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
from odoo import api, models
from odoo.tools import float_compare

ACTIVE_STATES = {"confirmed", "progress", "to_close"}


class StockMove(models.Model):
    _inherit = "stock.move"

    @api.model
    def _is_syncable_finished_move(self, move):
        # Main finished move of an active MO in finished-moves mode: its
        # quantity drives the MO qty_producing.
        production = move.production_id
        return bool(
            production
            and production.show_finished_moves
            and move.product_id == production.product_id
            and not move.scrapped
            and production.state in ACTIVE_STATES
        )

    def _compute_quantity(self):
        # The finished move quantity is the sum of its lines. When the user
        # adds, removes or edits finished lines, compare it with qty_producing
        # and, if it changed, carry it to the MO without regenerating the lines.
        ctx = self.env.context
        qty_before = {}
        if not ctx.get("skip_qty_producing_sync"):
            qty_before = {
                move.id: move.production_id.qty_producing
                for move in self
                if self._is_syncable_finished_move(move)
            }

        res = super()._compute_quantity()

        for move in self.filtered(lambda m: m.id in qty_before):
            if float_compare(
                move.quantity,
                qty_before[move.id],
                precision_rounding=move.product_uom.rounding,
            ):
                move.production_id.with_context(
                    skip_qty_producing_sync=True,
                    skip_serial_regeneration=True,
                )._sync_qty_producing_from_move(move.quantity)

        return res

    def _set_quantity(self):
        # Same as _compute_quantity, when the finished move quantity is
        # typed directly on the move.
        syncable = self.filtered(self._is_syncable_finished_move)
        res = super()._set_quantity()

        if not self.env.context.get("skip_qty_producing_sync"):
            for move in syncable:
                move.production_id.with_context(
                    skip_qty_producing_sync=True,
                    skip_serial_regeneration=True,
                )._sync_qty_producing_from_move(move.quantity)

        return res

    def action_show_details(self):
        self.ensure_one()
        action = super().action_show_details()
        production = self.production_id or self.raw_material_production_id
        if production and not production.show_finished_moves:
            return action
        # The detailed operations open full page. On tracked moves not done,
        # lots are typed as text (lot_name) and created at validation. For the
        # finished serial move, the next serial and the MO quantity are passed
        # to prefill the "Generate Serials" dialog (generate_serials.esm.js).
        action["target"] = "current"
        ctx = action.setdefault("context", {})

        production = self.production_id
        product = self.product_id

        if production and product.tracking != "none" and self.state != "done":
            ctx["show_lot_name_instead_lot_id"] = True

        if (
            production
            and product.tracking == "serial"
            and production.product_id == product
            and self.state != "done"
        ):
            ctx.update(
                {
                    "mo_next_serial": production._increment_serial_number(
                        production.last_manufactured_lot
                    )
                    or "",
                    "mo_product_qty": int(production.product_qty),
                }
            )

        return action

    @api.model
    def action_generate_lot_line_vals(self, context, mode, first_lot, count, lot_text):
        # Without the picking type the standard does not create the lots right
        # away; they stay as lot_name until the MO is validated.
        if context.get("show_lot_name_instead_lot_id"):
            context = dict(context)
            context.pop("default_picking_type_id", None)
        return super().action_generate_lot_line_vals(
            context, mode, first_lot, count, lot_text
        )

    def _compute_forecast_information(self):
        # A component that already holds what the current qty_producing needs
        # is shown as available, even if the rest of its demand is not reserved.
        res = super()._compute_forecast_information()
        for move in self.filtered(
            lambda m: m.raw_material_production_id.show_finished_moves
            and m.state in ("assigned", "partially_available")
            and float_compare(
                m.quantity,
                m.should_consume_qty,
                precision_rounding=m.product_uom.rounding,
            )
            >= 0
        ):
            move.forecast_availability = move.product_qty
        return res

    @api.depends(
        "has_tracking",
        "picking_type_id.use_create_lots",
        "picking_type_id.use_existing_lots",
        "state",
    )
    def _compute_display_assign_serial(self):
        # The finished serial move always shows the "Generate Serials" button,
        # since its serials are managed on its lines.
        res = super()._compute_display_assign_serial()
        for move in self.filtered(
            lambda m: m.product_id.tracking == "serial"
            and m.production_id.show_finished_moves
            and m.production_id.product_id == m.product_id
        ):
            move.display_assign_serial = True
        return res
