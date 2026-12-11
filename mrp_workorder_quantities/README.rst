.. image:: https://img.shields.io/badge/license-AGPL--3-blue.svg
   :target: https://opensource.org/licenses/AGPL-3.0
   :alt: License: AGPL-3

=========================
MRP Work Order Quantities
=========================

* New field "Material Control by Operation" in "Operation Types", shown
  only for manufacturing operation types. It is unchecked by default. All
  the features below, including the new fields, apply only to the
  manufacturing orders whose operation type has it checked; the rest of the
  manufacturing orders work as standard.

* In manufacturing orders whose operation type has "Material Control by
  Operation" checked, when a time tracking line with a reported amount is
  created or deleted, or its reported amount is changed, the quantity of
  the work order component moves is set to "Total Reported WO"
  multiplied by the component ratio of the bill of materials, and the moves
  are marked as picked. If the total goes back to 0, the quantity is set to 0
  and the moves are no longer marked as picked. Done or cancelled moves and
  extra components without initial demand are not changed.

* New computed field "Last Work Order" in work orders, checked when the
  work order is not cancelled and its sequence is the highest among the
  work orders of its manufacturing order that are not cancelled. It is shown
  in the work order form and, as an optional hidden column after the
  sequence, in the work order list.

* New computed field "Total Reported WOs" in work orders: the sum of the
  "Total Reported WO" of the work orders with the same sequence of all the
  manufacturing orders of the same procurement group, that is, of the
  manufacturing order and all its backorders. Cancelled work orders and work
  orders of cancelled manufacturing orders are not added. It is shown in the
  work order list after "Total Reported WO".

* In manufacturing orders whose operation type has "Material Control by
  Operation" checked, when a time tracking line with a reported amount is
  created or deleted, or its reported amount is changed, an error is raised
  if the "Total Reported WO" of any work order of the manufacturing order is
  greater than the quantity producing, or greater than the lowest "Total
  Reported WO" of the work orders with a lower sequence. Cancelled work
  orders are not checked. For example, if the first work order reports
  5 + 5 and the second one 8, the third one cannot report more than 8. A
  work order cannot report anything while a previous one has nothing
  reported. Once a work order is finished or cancelled, its reported
  quantities cannot be changed; its times can.

* In the wizard to pause or finish a work order, in manufacturing orders
  whose operation type has "Material Control by Operation" checked, new
  field "Total Reported Previous WO": the lowest "Total Reported WO" of the
  work orders with a lower sequence. The "Total Reported WO" of this work
  order cannot be greater than it. It is not shown in the first work order.

* New group "Close Last Work Order", in "Extra Rights". The "Done" button
  of the work orders is hidden in all the work orders but the last one. In
  the last one, it is only shown to the users of this group, and only when
  its "Total Reported WO" is equal to the quantity producing, which means
  that all the work orders have reported it. Finishing the last work order
  also finishes all the previous work orders that are not finished or
  cancelled. Work orders cannot be finished in any other way until all of
  them have reported the quantity producing.

* The "Produce" and "Produce All" buttons of the manufacturing order are
  shown as in the standard, but only when all the work orders that are not
  cancelled are finished, and only to the users of the "Close Last Work
  Order" group; otherwise, the manufacturing order cannot be produced. The
  same buttons are also shown in the form of the last work order. As in the
  standard, if the quantity producing is lower than the quantity to produce,
  a backorder is created for the rest, with its work orders starting from
  zero.

* New computed fields in manufacturing orders: "Last WO Reported Quantity",
  the "Total Reported WO" of the last work order, and "Pending Producing
  Quantity", the quantity being produced minus "Last WO Reported Quantity".
  They are shown in the manufacturing order form, below the quantity, and as
  optional visible columns after the unit of measure in the manufacturing
  order list.

* The quantity producing cannot be lower than the "Total Reported WO" of any
  work order, and it cannot be changed once all the work orders are
  finished.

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
