.. image:: https://img.shields.io/badge/licence-AGPL--3-blue.svg
    :target: http://www.gnu.org/licenses/agpl-3.0-standalone.html
    :alt: License: AGPL-3

=======================================
MRP productivity employee hr attendance
=======================================

This module links employee attendances with work order time tracking.

* When the "Check Out" of an attendance is filled in, either when the employee
  checks out or when an attendance is created or edited with a check out, the
  module looks for all open "Workcenter Productivity" records of that employee.
  These are the time tracking lines linked to a work order whose "End Date" is
  still empty.

* Each of those records is paused automatically through the "Update workcenter
  productivity" wizard from the "MRP Productivity Employee" module, with the
  "Pause" action. This gives the same result as the employee pressing "Pause"
  on the work order: their time tracking line is closed and the work order is
  set back to pending for that employee only. Time tracking lines of other
  employees on the same work order are not affected.
  
* This way, an employee who leaves at the end of the day does not leave work
  orders running in their name, and the time recorded on the work orders
  matches the time they were present.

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

* Ana Juaristi <anajuaristi@avanzosc.es>
* Alfredo de la Fuente <alfredodelafuente@avanzosc.es>
