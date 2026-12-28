.. image:: https://img.shields.io/badge/licence-AGPL--3-blue.svg
    :target: http://www.gnu.org/licenses/agpl-3.0-standalone.html
    :alt: License: AGPL-3

=======================
Manufacturing Usability
=======================

* **Work Order Buttons in Form View**: Adds Start, Pause, Done, Block, and Unblock buttons to the Work Order form view.
* **Link from Manufacturing Order to Work Orders**: Adds a stat button in the Manufacturing Order form to associated Work Orders.
* **Introduces the “Show Always Detailed Operations in Manufacturing” security group**: Users belonging to this group will always see the detailed operations (raw material move lines) in Manufacturing Orders, while the standard behavior is preserved for other users.
* **Improved Button Visibility**:
  * The “Check Availability” button is now only visible if there are components in a confirmed or partially available state.
  * The “Unreserve” button is only shown when at least one component is fully reserved (assigned).
* **In Bill of Material Line Form View**: Show "Parent BoM" field.
* **In Work Order Tree View**: Show "Production State" field.
* **In Work Order Search View**: Allow searching and grouping by manufacturing order status.

Bug Tracker
===========

Bugs are tracked on `GitHub Issues
<https://github.com/avanzosc/mrp-addons/issues>`_. In case of trouble,
please check there if your issue has already been reported. If you spotted
it first, help us smash it by providing detailed and welcomed feedback.

Do not contact contributors directly about support or help with technical issues.

Credits
=======

Contributors
------------

* Berezi Amubieta <bereziamubieta@avanzosc.es>
* Alfredo de la Fuente <alfredodelafuente@avanzosc.es>
* Ana Juaristi <anajuaristi@avanzosc.es>
