.. image:: https://img.shields.io/badge/license-AGPL--3-blue.svg
   :target: https://opensource.org/licenses/AGPL-3.0
   :alt: License: AGPL-3

=========================
MRP Work Order Quantities
=========================

* New field "Material Control by Operation" in "Operation Types", shown
  only for manufacturing operation types. It is unchecked by default.

* In manufacturing orders whose operation type has "Material Control by
  Operation" checked, when a time tracking line with a reported amount is
  created or deleted, or its reported amount is changed, the quantity of
  the work order component moves is set to "Total Reported WO"
  multiplied by the component ratio of the bill of materials, and the moves
  are marked as picked. If the total goes back to 0, the quantity is set to 0
  and the moves are no longer marked as picked. Done or cancelled moves and
  extra components without initial demand are not changed.

* New computed field "Last Work Order" in work orders, checked when the
  work order sequence is the highest among the work orders of its
  manufacturing order. It is shown in the work order form and, as an
  optional hidden column after the sequence, in the work order list.

* New computed field "Total Reported WOs" in work orders: the sum of the
  "Total Reported WO" of the work orders of the same manufacturing order
  with the same sequence. If there is only one work order with that
  sequence, it is equal to its "Total Reported WO". It is shown in the work
  order list after "Total Reported WO".

* In manufacturing orders whose operation type has "Material Control by
  Operation" checked, when a time tracking line with a reported amount is
  created or deleted, or its reported amount is changed, an error is raised
  if the "Total Reported WOs" of any work order of the manufacturing order
  is greater than the quantity being produced, or greater than the lowest
  "Total Reported WOs" of the work orders with a lower sequence. For
  example, if the first work order reports 5 + 5 and the second one 8, the
  third one cannot report more than 8. A work order cannot report anything
  while a previous one has nothing reported. Once the manufacturing order is
  done or cancelled, the reported quantities cannot be changed.

* In the wizard to pause or finish a work order, in manufacturing orders
  whose operation type has "Material Control by Operation" checked, new
  field "Total Reported Previous WOs": the lowest "Total Reported WOs" of the
  work orders with a lower sequence. The "Total Reported WOs" of this work
  order cannot be greater than it. It is not shown in the first work order.

* In manufacturing orders with work orders whose operation type has
  "Material Control by Operation" checked, only the "Produce All" button is
  shown, and only when the "Total Reported WOs" of the last work order is
  greater than 0. In that case, the "Produce All" button is also
  shown in the form of the last work order, and it produces the
  manufacturing order in the same way. When the manufacturing order is
  produced, the quantity produced is the "Total Reported WOs" of the last
  work order, and the backorder, if any, is created by the standard for the
  rest of the quantity to produce, with its work orders starting from zero.
  The
  components consumed by the pieces lost along the way stay in the original
  manufacturing order, and each of its work orders keeps its "Total
  Reported WO" as quantity produced.

* New computed fields in manufacturing orders: "Last WO Reported Quantity",
  the "Total Reported WOs" of the last work order, and "Pending Producing
  Quantity", the quantity being produced minus "Last WO Reported Quantity".
  They are shown in the manufacturing order form, below the quantity, and as
  optional visible columns after the unit of measure in the manufacturing
  order list.

* In manufacturing orders with work orders whose operation type has
  "Material Control by Operation" checked, while they are not done or
  cancelled, the quantity being produced cannot be lower than the "Total
  Reported WOs" of any work order, and once a work order is finished
  neither the quantity being produced nor the quantity to produce can be
  changed. The quantity set automatically when producing is not restricted.

Bug Tracker
===========

Bugs are tracked on `GitHub Issues
<https://github.com/avanzosc/mrp-addons/issues>`_. In case of trouble,
please check there if your issue has already been reported. If you spotted
it first, help us smash it by providing detailed and welcomed feedback.

Credits
=======

Contributors
------------

* Lucía Echeverría <luciaecheverria@avanzosc.es>
* Ana Juaristi <anajuaristi@avanzosc.es>

Do not contact contributors directly about support or help with technical issues.
