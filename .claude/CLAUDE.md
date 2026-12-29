# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in
this repository.

## What this repository is

AvanzOSC's `mrp-addons` repository for **Odoo 18.0**: a flat collection of ~40 addons
extending manufacturing (`mrp`), one per top-level directory, with no shared Python
package. Each addon has a `__manifest__.py` (`version` of the form `18.0.x.y.z`,
`author` including "AvanzOSC", `license` normally AGPL-3). Python files start with
`# Copyright <year> <Name> - AvanzOSC` and the AGPL-3 license line.

`README.rst` is written by hand: edit it directly when the addon's behaviour changes.
The exception is any addon with a `readme/` folder (currently only
`mrp_production_cost`), whose `README.rst` is generated from those fragments by the
`oca-gen-addon-readme` hook: edit the fragments instead.

Most addons only depend on `mrp`. Other dependencies come from AvanzOSC's `odoo-addons`
(e.g. `machine_manager`, `stock_move_cost`, `custom_descarga`) and from OCA, mainly
`manufacture` (e.g. `mrp_workorder_sequence`, `mrp_bom_attribute_match`,
`quality_control_oca`).

## How the addons interact

Most addons are independent, but many override the same `mrp.production` and
`mrp.workorder` methods (`button_mark_done`, `button_start`, `button_finish`, `write`).
Before changing one, grep for the other overrides in the repo.

- **Employee time tracking**: `mrp_productivity_employee` makes the work order buttons
  `button_start` / `button_pending` / `button_finish` return the
  `wiz.update.workcenter.productivity` wizard instead of acting. The wizard calls the
  same method again with a `from_wizard_button_*` context key, and only then does the
  action run (`button_mark_done` sets `from_button_mark_done` to skip the wizard on
  finish). Code calling these buttons, or overriding them, must handle both passes.
  `button_start` does not call `super()` in either pass.
  - `mrp_productivity_employee_hr_attendance` links those time trackings with attendance
    check-in and check-out, reusing the wizard from code.
  - `mrp_workorder_quantities` controls component consumption and work order closing
    from the quantities reported in the wizard, only for operation types with
    `material_control_by_operation`.
- **Finished moves**: `mrp_show_finished_moves` keeps `qty_producing`, the finished move
  lines and lots/serials in sync, only when `show_finished_moves` is set (from the
  operation type). Context keys such as `skip_qty_producing_sync`, `skip_action_assign`
  and `skip_auto_pick` prevent the sync from recursing: keep passing them in new writes
  from this code.
- **Deconstruction**: `mrp_production_deconstruction` is the base of
  `mrp_production_emptying_location` and `custom_mrp_line_cost`.
- `mrp_machine_relation` and `mrp_product_template_lineal` are `auto_install`: they get
  installed whenever their dependencies are.

## Lint and format

CI runs pre-commit on every PR; locally it only runs on `git commit` after
`pre-commit install`. It follows the OCA setup (`.pre-commit-config.yaml`): ruff (lint
and format, config in `.ruff.toml`, py310, isort sections `odoo` / `odoo.addons`),
pylint-odoo (`.pylintrc` optional checks, `.pylintrc-mandatory` blocking), prettier with
the XML plugin, eslint, the OCA module and `.po` checks, and generators: whool (each
addon's `pyproject.toml`) and `oca-gen-external-dependencies` (`requirements.txt`, from
the manifests' `external_dependencies`). CI fails if generated files are not committed.

```bash
pre-commit run --files <addon>/path/to/file.py   # lint specific files
pre-commit run --all-files                       # whole repo (slow)
```

If ruff-format or prettier rewrite files during `git commit`, the commit is aborted:
review the changes, `git add` them again and recommit. `en.po` files are forbidden;
translations go in `i18n/<lang>.po` plus the regenerated `i18n/<addon>.pot`.

## Tests

Tests are Odoo `TransactionCase` classes in `<addon>/tests/`, run through Odoo itself;
there is no standalone test runner. For addons without tests, installing or updating the
addon is still the minimum check, as it validates views and data:

```bash
# Install the addon with its tests in a scratch database
odoo -c <odoo.conf> -d <test_db> -i <addon> --test-enable --stop-after-init
# Single test class or method (Odoo test tags)
odoo -c <odoo.conf> -d <test_db> -u <addon> --test-tags /<addon>:TestClass.test_method --stop-after-init
```

The `addons_path` must include this repo, the OCA dependencies and AvanzOSC's
`odoo-addons`. `odoo` is `odoo-bin` when running from a source checkout.

CI (`.github/workflows/test.yml`) runs against both Odoo and OCB (OCA's `py3.10` CI
containers) on PRs to `18.0*` and pushes to `18.0`, and **only tests the addons
changed** in the diff. `.github/scripts/ci_prepare_addons.py` resolves dependencies
(this repo → cloned sibling AvanzOSC repos → Odoo core → OCA wheels via pip), skips
addons whose dependencies cannot be found (Enterprise/private) and exports `TEST_ADDONS`
/ `DEP_ADDONS`. The run fails on any `ERROR` or `CRITICAL` line in the Odoo log, not
only on failing tests, so even an addon without tests gets an install check. To run it
for specific addons, use the workflow's manual `workflow_dispatch` with a
comma-separated `addons` list.

## Git conventions

- Work for one addon happens on a branch named `18.0-<addon>`, pushed to a personal
  fork; PRs target `18.0`.
- Commit subjects are `[TAG] <addon>: <summary>`, with `TAG` one of `ADD`, `IMP`, `FIX`,
  `MIG`, `REF`, and **no** `[18.0]` version prefix, even though older commits in the
  history use `[18.0][TAG]`. Use `ci` as the scope for workflow changes.
- PR titles **do** carry the target version: `[18.0][TAG] <addon>: <summary>`.
- When a change needs data migration, bump the manifest `version` and add
  `migrations/<version>/pre-migration.py` / `post-migration.py` (usually with
  `openupgradelib`, declared in `external_dependencies`, or plain SQL). Odoo only runs
  scripts for versions above the installed one.
