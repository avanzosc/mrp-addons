# Copyright 2025 Lucía Echeverría - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
import re

from odoo import _, api, fields, models
from odoo.tools import float_compare, float_is_zero, float_round

ACTIVE_STATES = {"confirmed", "progress", "to_close"}


class MrpProduction(models.Model):
    _inherit = "mrp.production"

    last_manufactured_lot = fields.Char(
        compute="_compute_last_manufactured_lot",
        inverse="_inverse_last_manufactured_lot",
        help="Serial numbers are generated starting from this value plus one. "
        "Changing it on a confirmed manufacturing order regenerates the "
        "finished serial numbers that are not done. Clear it to use the last "
        "manufactured lot again.",
    )
    manual_last_manufactured_lot = fields.Char(
        copy=False,
    )
    show_finished_moves = fields.Boolean(
        related="picking_type_id.show_finished_moves",
    )

    @api.depends("product_id", "manual_last_manufactured_lot")
    def _compute_last_manufactured_lot(self):
        for production in self:
            production.last_manufactured_lot = (
                production.manual_last_manufactured_lot
                or production._get_last_manufactured_lot()
            )

    def _inverse_last_manufactured_lot(self):
        for production in self:
            real_lot = production._get_last_manufactured_lot()
            value = (production.last_manufactured_lot or "").strip() or False
            # Only a value different from the real last done serial is stored,
            # so clearing the field (or typing the real one) makes the MO follow
            # the real last manufactured lot again.
            production.manual_last_manufactured_lot = (
                value if value != real_lot else False
            )
            # A new starting point means the pending serials are wrong:
            # regenerate all of them (force) from the new value.
            if (
                production.show_finished_moves
                and production.state in ACTIVE_STATES
                and production.product_id.tracking == "serial"
            ):
                production.with_context(
                    skip_qty_producing_sync=True
                )._auto_generate_finished_serials(
                    last_lot=value or real_lot, force=True
                )

    def _get_last_manufactured_lot(self):
        self.ensure_one()
        if self.product_id.tracking != "serial":
            return False
        last_line = self.env["stock.move.line"].search(
            [
                ("product_id", "=", self.product_id.id),
                ("lot_id", "!=", False),
                ("state", "=", "done"),
            ],
            order="id desc",
            limit=1,
        )
        return last_line.lot_id.name if last_line else False

    def write(self, vals):
        # Keep the lot name before the write so that, when only the lot changes,
        # the finished lines that still carry the old (automatic) lot can be
        # renamed while lines with a lot typed by hand are left untouched.
        old_lot_names = {}
        lot_only_change = "lot_producing_id" in vals and "qty_producing" not in vals
        if lot_only_change:
            for production in self:
                if production.product_id.tracking == "lot":
                    old_lot_names[production.id] = (
                        production.lot_producing_id.name
                        if production.lot_producing_id
                        else False
                    )

        res = super().write(vals)

        productions = self.filtered("show_finished_moves")
        if not productions or (
            "qty_producing" not in vals and "lot_producing_id" not in vals
        ):
            return res

        ctx = self.env.context

        # skip_qty_producing_sync is set by the module's own internal writes
        # (confirmation, split, sync from the finished move...) so that they do
        # not trigger the finished lines regeneration again.
        if ctx.get("skip_qty_producing_sync"):
            return res

        active = productions.filtered(lambda p: p.state in ACTIVE_STATES)

        # Serial: one finished line per unit. Missing serials are added up to
        # qty_producing; existing ones are kept.
        for production in active.filtered(lambda p: p.product_id.tracking == "serial"):
            production.with_context(
                skip_qty_producing_sync=True
            )._auto_generate_finished_serials()

        # Lot and untracked: a single finished line. A lot change renames the
        # automatic lines; a quantity change recreates the line with
        # qty_producing.
        for production in active.filtered(lambda p: p.product_id.tracking != "serial"):
            if lot_only_change:
                new_name = (
                    production.lot_producing_id.name
                    if production.lot_producing_id
                    else False
                )
                old_name = old_lot_names.get(production.id)
                for move in production.move_finished_ids:
                    if (
                        move.product_id == production.product_id
                        and not move.raw_material_production_id
                    ):
                        eligible = move.move_line_ids.filtered(
                            lambda ml: ml.state not in ("done", "cancel")
                        )
                        auto = eligible.filtered(
                            lambda ml, oldn=old_name: not ml.lot_name
                            or ml.lot_name == oldn
                        )
                        if auto:
                            auto.write({"lot_name": new_name or False, "lot_id": False})
            else:
                production.with_context(
                    skip_qty_producing_sync=True
                )._auto_regenerate_lot_finished_line()

        return res

    def action_confirm(self):
        res = super().action_confirm()
        # In this mode the whole quantity is producing from confirmation, so
        # the finished lines (one per serial) can be reviewed and edited before
        # producing.
        for production in self.filtered("show_finished_moves"):
            production.with_context(skip_qty_producing_sync=True).write(
                {"qty_producing": production.product_qty}
            )
            if production.product_id.tracking == "serial":
                production._auto_generate_finished_serials()
        return res

    @api.onchange("qty_producing", "lot_producing_id")
    def _onchange_producing(self):
        # The standard flow for serial products works with one unit and
        # lot_producing_id. Here each unit has its serial on a finished line,
        # so the module's _set_qty_producing is called directly.
        if self.show_finished_moves and self.product_id.tracking == "serial":
            self.sudo()._set_qty_producing(False)
            return
        return super()._onchange_producing()

    @api.onchange("lot_producing_id")
    def _onchange_lot_producing_id_warning(self):
        if (
            self.show_finished_moves
            and self._origin.id
            and self.lot_producing_id
            and self._origin.lot_producing_id != self.lot_producing_id
        ):
            return {
                "warning": {
                    "title": _("Production Lot Change"),
                    "message": _(
                        "This change will reassign the lot on all finished "
                        "product move lines that do not already have a "
                        "manually set different lot and are not in done or "
                        "cancelled state.\n\n"
                        "Save the manufacturing order to confirm, or discard"
                        " to cancel."
                    ),
                }
            }

    def button_mark_done(self):
        # Before validating, warn when the finished lines do not match
        # qty_producing or the work orders. The wizard can align them.
        for production in self.filtered("show_finished_moves"):
            finished_move = production.move_finished_ids.filtered(
                lambda m, p=production: m.product_id == p.product_id
            )
            if not finished_move:
                continue

            quantity_done = finished_move.quantity

            if quantity_done and quantity_done != production.qty_producing:
                return self._launch_qty_warning(
                    production,
                    _(
                        "Producing vs Done quantity mismatch detected:\n\n"
                        "• Manufacturing Order reports %(planned)s units"
                        " producing.\n"
                        "• Manufacturing Order finished moves report"
                        " %(actual)s units produced.\n\n"
                        "If you choose 'Yes', the system will:\n"
                        "1. Set 'Quantity Producing' to match 'Quantity"
                        " Done'.\n"
                        "2. Update all related WOs' 'Quantity Producing'"
                        " and 'Quantity Produced'.\n"
                        "3. Continue marking the Manufacturing Order as"
                        " done."
                    )
                    % {"planned": production.qty_producing, "actual": quantity_done},
                    yes_label=_("Yes, adjust quantities and proceed"),
                    no_label=_("No, review data first"),
                )

            wo = finished_move.workorder_id
            if wo and quantity_done and wo.qty_produced != quantity_done:
                return self._launch_qty_warning(
                    production,
                    _(
                        "Work Order vs Manufacturing Order quantity"
                        " mismatch detected:\n\n"
                        "• Work Orders report %(wo_qty)s units produced.\n"
                        "• Manufacturing Order finished moves report"
                        " %(mo_qty)s units produced.\n\n"
                        "If you choose 'Yes', the system will:\n"
                        "1. Set 'Quantity Producing' to match 'Quantity"
                        " Done'.\n"
                        "2. Update all related Work Orders' 'Quantity"
                        " Producing' and 'Quantity Produced'.\n"
                        "3. Continue marking the Manufacturing Order as"
                        " done."
                    )
                    % {"wo_qty": wo.qty_produced, "mo_qty": quantity_done},
                    yes_label=_("Yes, adjust quantities and proceed"),
                    no_label=_("No, review data first"),
                )

        # The standard only fills quantities and the lot at validation when
        # qty_producing is 0, but here it is set from confirmation. Do it here:
        # generate the lot if missing and align components and by-products with
        # qty_producing. The finished move is left as it is, because its lines
        # are the ones the user reviewed.
        for production in self.filtered(
            lambda p: p.show_finished_moves
            and p.state in ACTIVE_STATES
            and not float_is_zero(
                p.qty_producing, precision_rounding=p.product_uom_id.rounding
            )
        ):
            if (
                production.product_id.tracking == "lot"
                and not production.lot_producing_id
            ):
                production.action_generate_serial()
            production.with_context(skip_finished_product_move=True).set_qty_producing()

        previous_productions = self.procurement_group_id.mrp_production_ids

        res = super().button_mark_done()

        for production in self.filtered("show_finished_moves"):
            if production.qty_produced > production.product_qty:
                production.product_qty = production.qty_produced

            # Backorders are created during the validation, when the serials
            # just produced were not done yet. Regenerate their serials from the
            # updated last manufactured lot. MOs that already existed in the
            # same procurement group are not touched.
            if not production.procurement_group_id:
                continue
            backorders = (
                self.env["mrp.production"].search(
                    [
                        (
                            "procurement_group_id",
                            "=",
                            production.procurement_group_id.id,
                        ),
                        ("id", "!=", production.id),
                        ("state", "!=", "done"),
                    ]
                )
                - previous_productions
            )
            for backorder in backorders:
                backorder.invalidate_recordset(["last_manufactured_lot"])
                if (
                    backorder.last_manufactured_lot
                    and backorder.product_id.tracking == "serial"
                ):
                    backorder._auto_generate_finished_serials(force=True)

        return res

    @staticmethod
    def _is_wo_auto_picked(move):
        # Finishing a work order picks its components (standard). Those manual
        # components were not set by the user, so they are still recalculated
        # when qty_producing changes.
        return bool(
            move.manual_consumption
            and move.picked
            and move.workorder_id
            and move.workorder_id.state == "done"
        )

    def _set_qty_producing(self, pick_manual_consumption_moves=True):
        serial_productions = self.filtered(
            lambda p: p.show_finished_moves and p.product_id.tracking == "serial"
        )
        other_productions = self - serial_productions

        # Lot and untracked products use the standard. Components picked by a
        # finished work order are unpicked first so they follow qty_producing.
        if other_productions:
            for production in other_productions.filtered("show_finished_moves"):
                production.move_raw_ids.filtered(self._is_wo_auto_picked).write(
                    {"picked": False}
                )
            return super(MrpProduction, other_productions)._set_qty_producing(
                pick_manual_consumption_moves
            )

        # Serial products: same logic as the standard _set_qty_producing, but
        # without forcing qty_producing to 1, since one MO produces several
        # serials. skip_finished_product_move leaves the finished move alone
        # when the change comes from its own lines.
        skip_finished_product_move = self.env.context.get("skip_finished_product_move")
        for production in serial_productions:
            is_waiting = (
                production.warehouse_id.manufacture_steps != "mrp_one_step"
                and production.picking_ids.filtered(
                    lambda p, prod=production: (
                        p.picking_type_id == prod.warehouse_id.pbm_type_id
                        and p.state not in ("done", "cancel")
                    )
                )
            )

            moves = production.move_raw_ids.filtered(
                lambda m, iw=is_waiting: not iw or m.product_id.tracking == "none"
            ) | production.move_finished_ids.filtered(
                lambda m, prod=production: m.product_id != prod.product_id
                or (
                    m.product_id.tracking == "serial" and not skip_finished_product_move
                )
            )

            for move in moves:
                # As in the standard: picked by-products and manual components
                # picked by the user keep the quantity that was set.
                is_byproduct = move in production.move_byproduct_ids
                if move.picked and (
                    is_byproduct
                    or (move.manual_consumption and not self._is_wo_auto_picked(move))
                ):
                    continue
                if move.sudo()._should_bypass_set_qty_producing():
                    continue

                new_qty = float_round(
                    (production.qty_producing - production.qty_produced)
                    * move.unit_factor,
                    precision_rounding=move.product_uom.rounding,
                )
                move._set_quantity_done(new_qty)

                # The finished serial move is never picked here: its serials
                # are reviewed on its lines.
                if (
                    (not move.manual_consumption or pick_manual_consumption_moves)
                    and move.quantity
                    and not is_byproduct
                    and (
                        move.product_id != production.product_id
                        or not move.production_id
                        or move.product_id.tracking != "serial"
                    )
                ):
                    move.picked = True

    def _split_productions(
        self, amounts=False, cancel_remaining_qty=False, set_consumed_qty=False
    ):
        all_productions = super()._split_productions(
            amounts=amounts,
            cancel_remaining_qty=cancel_remaining_qty,
            set_consumed_qty=set_consumed_qty,
        )
        # The new MOs (backorders or split parts) start producing their whole
        # quantity, like a confirmed MO in this mode.
        for production in (all_productions - self).filtered(
            lambda p: p.show_finished_moves and p.state in ACTIVE_STATES
        ):
            production.with_context(skip_qty_producing_sync=True).write(
                {"qty_producing": production.product_qty}
            )
            if production.product_id.tracking == "serial":
                production._auto_generate_finished_serials()
        return all_productions

    def _sync_qty_producing_from_move(self, new_qty):
        # Called when the finished move quantity changes (lines added, removed
        # or edited): qty_producing follows it, and so do components and
        # by-products. Nothing is done if the quantity is already the same,
        # which also stops the recursion between both sides.
        self.ensure_one()
        if not float_compare(
            new_qty, self.qty_producing, precision_rounding=self.product_uom_id.rounding
        ):
            return
        self.write({"qty_producing": new_qty})
        self.with_context(skip_finished_product_move=True).set_qty_producing()
        # When the change comes from the finished lines themselves
        # (skip_serial_regeneration), those lines are kept as they are.
        if not self.env.context.get("skip_serial_regeneration"):
            if self.product_id.tracking == "serial":
                self._auto_generate_finished_serials()
            elif self.product_id.tracking == "lot":
                self._auto_regenerate_lot_finished_line()

    def update_quantity_done(self):
        # "Yes" in the quantity warning: the finished lines are taken as the
        # truth and qty_producing and the work orders are aligned with them.
        for production in self:
            finished_move = production.move_finished_ids.filtered(
                lambda m, p=production: m.product_id == p.product_id
            )
            if not finished_move:
                continue
            quantity_done = finished_move.quantity
            production.qty_producing = quantity_done
            production._onchange_producing()
            for wo in production.workorder_ids:
                wo.qty_producing = quantity_done
                wo.qty_produced = quantity_done

    def _auto_generate_finished_serials(self, last_lot=None, force=False):
        self.ensure_one()
        self_ctx = self.with_context(skip_qty_producing_sync=True)

        qty = self_ctx.qty_producing or self_ctx.product_qty
        if not qty or qty <= 0:
            return

        finished_move = self_ctx.move_finished_ids.filtered(
            lambda m: m.product_id == self_ctx.product_id
        )
        if not finished_move:
            return

        # Lines that already have a serial are kept, as they may have been
        # typed by hand. Only the missing serials are created, continuing from
        # the last kept one. With force, every line is regenerated from
        # last_lot or the last manufactured lot.
        kept_lines = self.env["stock.move.line"]
        if not force:
            kept_lines = finished_move.move_line_ids.filtered(
                lambda ml: ml.lot_name or ml.lot_id
            )
        count = int(qty) - len(kept_lines)
        if count <= 0:
            return
        if kept_lines:
            last_line = kept_lines.sorted("id")[-1]
            last_lot = last_line.lot_name or last_line.lot_id.name

        first_lot = self_ctx._increment_serial_number(
            last_lot or self_ctx.last_manufactured_lot
        )
        if not first_lot:
            return

        # Same values the standard "Generate Serials" dialog uses.
        context = {
            "default_product_id": finished_move.product_id.id,
            "default_location_dest_id": finished_move.location_dest_id.id,
            "default_location_id": finished_move.location_id.id,
            "default_tracking": finished_move.product_id.tracking,
            "default_quantity": qty,
            "default_company_id": finished_move.company_id.id,
        }
        move_line_vals = self.env["stock.move"].action_generate_lot_line_vals(
            context=context,
            mode="generate",
            first_lot=first_lot,
            count=count,
            lot_text=None,
        )
        if not move_line_vals:
            return

        MoveLines = self.env["stock.move.line"].with_context(
            skip_qty_producing_sync=True
        )
        (finished_move.move_line_ids - kept_lines).unlink()

        for vals in move_line_vals:
            clean_vals = self._flatten_m2o_vals(vals)
            clean_vals["move_id"] = finished_move.id
            MoveLines.create(clean_vals)

    def _auto_regenerate_lot_finished_line(self):
        # Lot and untracked products: the finished move has a single line with
        # the whole qty_producing and the MO lot (empty if untracked).
        self.ensure_one()
        self_ctx = self.with_context(skip_qty_producing_sync=True)

        qty = self_ctx.qty_producing
        if not qty or qty <= 0:
            return

        finished_move = self_ctx.move_finished_ids.filtered(
            lambda m: m.product_id == self_ctx.product_id
        )
        if not finished_move:
            return

        finished_move.with_context(skip_qty_producing_sync=True).move_line_ids.unlink()

        self.env["stock.move.line"].with_context(skip_qty_producing_sync=True).create(
            {
                "move_id": finished_move.id,
                "product_id": finished_move.product_id.id,
                "product_uom_id": finished_move.product_uom.id,
                "location_id": finished_move.location_id.id,
                "location_dest_id": finished_move.location_dest_id.id,
                "company_id": finished_move.company_id.id,
                "quantity": qty,
                "lot_name": self_ctx.lot_producing_id.name or "",
            }
        )

    @staticmethod
    def _increment_serial_number(serial):
        # Adds one to the last number of the serial, keeping its zero padding
        # and the text around it: "LOT-0099A" -> "LOT-0100A".
        if not serial:
            return None
        match = re.search(r"(\d+)(?!.*\d)", serial)
        if not match:
            return serial
        number = match.group(1)
        incremented = str(int(number) + 1).zfill(len(number))
        prefix, *suffix = serial.rsplit(number, 1)
        return prefix + incremented + (suffix[0] if suffix else "")

    @staticmethod
    def _flatten_m2o_vals(vals):
        # action_generate_lot_line_vals returns many2one values for the web
        # client ({"id": ..., "display_name": ...}); create() needs the id only.
        return {
            key: value["id"] if isinstance(value, dict) and "id" in value else value
            for key, value in vals.items()
        }

    def action_show_finished_move_lines(self):
        self.ensure_one()
        related_productions = self.env["mrp.production"].search(
            [("procurement_group_id", "=", self.procurement_group_id.id)]
        )
        finished_lines = related_productions.mapped("move_finished_ids.move_line_ids")
        return {
            "type": "ir.actions.act_window",
            "name": _("Finished Move Lines"),
            "view_mode": "list",
            "res_model": "stock.move.line",
            "domain": [("id", "in", finished_lines.ids)],
            "context": {"default_procurement_group_id": self.procurement_group_id.id},
        }

    def action_show_finished_move_lines_result_packages(self):
        self.ensure_one()
        packages = self.mapped("move_finished_ids.move_line_ids.result_package_id")
        return {
            "type": "ir.actions.act_window",
            "name": _("Result Packages"),
            "view_mode": "list",
            "res_model": "stock.quant.package",
            "domain": [("id", "in", packages.ids)],
        }

    def _prepare_finished_extra_vals(self):
        # At validation the standard writes lot_producing_id on every finished
        # line. In this mode the lines keep their own lot, which may have been
        # typed by hand.
        if self.show_finished_moves and self.product_id.tracking == "lot":
            return {}
        return super()._prepare_finished_extra_vals()

    def _launch_qty_warning(self, production, message, yes_label, no_label):
        return {
            "name": _("Quantity Discrepancy Warning"),
            "type": "ir.actions.act_window",
            "res_model": "mrp.production.qty.warning",
            "view_mode": "form",
            "target": "new",
            "context": {
                "default_production_id": production.id,
                "default_warning_message": message,
                "default_yes_label": yes_label,
                "default_no_label": no_label,
            },
        }
