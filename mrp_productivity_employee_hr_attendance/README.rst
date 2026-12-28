.. image:: https://img.shields.io/badge/licence-AGPL--3-blue.svg
    :target: http://www.gnu.org/licenses/agpl-3.0-standalone.html
    :alt: License: AGPL-3

=======================================
MRP productivity employee hr attendance
=======================================

This module links employee attendances with work order time tracking.

Attendance check in when a work order is started
------------------------------------------------

* When a "Workcenter Productivity" record is created with an employee, for
  example when the employee is entered in the wizard that appears after
  pressing "Start" on a work order, the module first closes the employee's
  open attendances (without "Check Out") from previous days. The "Check Out"
  gets the same date as the "Check In", and as time the latest "Work to" of
  the working hours of the employee's contract schedule for that day of the
  week (or the employee's own schedule if there is no contract). If the
  "Check In" is later than that time, the "Check Out" is set equal to the
  "Check In".

* Then the module checks whether the employee already has an attendance whose
  "Check In" is on the same day as the "Start Date" of the record, open or
  closed. Only the date is compared, not the time. The day is calculated in
  the employee's time zone (or the user's time zone if the employee has none),
  so a work order started just after midnight counts for the correct day.

* If the employee already has an attendance on that day, nothing else is done.

* If there is no attendance on that day, a new attendance is created for the
  employee, with "Check In" equal to the "Start Date" of the time tracking
  record and no "Check Out". This way, an employee who starts working on a
  work order without having checked in is checked in automatically.

* If an attendance from a previous day could not be closed, because the
  schedule has no working hours for that day of the week, no new attendance is
  created, because Odoo only allows one open attendance per employee.

Work order pause when the employee checks out
---------------------------------------------

* When the "Check Out" of an attendance is filled in, either when the employee
  checks out or when an attendance is created or edited with a check out, the
  module looks for all open "Workcenter Productivity" records of that employee
  that started before the "Check Out". These are the time tracking lines linked
  to a work order whose "End Date" is still empty.

* Each of those records is paused automatically through the "Update workcenter
  productivity" wizard from the "MRP Productivity Employee" module, with the
  "Pause" action. This gives the same result as the employee pressing "Pause"
  on the work order: their time tracking line is closed and the work order is
  set back to pending for that employee only. Time tracking lines of other
  employees on the same work order are not affected.
  
* This way, an employee who leaves at the end of the day does not leave work
  orders running in their name, and the time recorded on the work orders
  matches the time they were present.

Attendance check out when a work order is finished
--------------------------------------------------

* When a work order is finished ("Finish" button) and its state becomes
  "Finished", the module goes through every employee in its time tracking
  lines.

* All open attendances of the employee (without "Check Out") are closed. The
  "Check Out" gets the same date as the "Check In", and as time the latest
  "Work to" of the working hours of the employee's contract schedule for that
  day of the week. If the employee has no contract, the employee's own working
  schedule is used. If the schedule has no working hours for that day, the
  attendance is left open. If the "Check In" is later than that time, the
  "Check Out" is set equal to the "Check In".

* If the employee has no attendance with "Check In" today (in the employee's
  time zone), one is created with "Check In" equal to the current time, and it
  is closed in the same way.

Automatic creation and modification fields
------------------------------------------

* New fields "Automatic Creation" and "Automatic Modification" in
  attendances. They are read only.

* "Automatic Creation" is checked when the attendance is created by the module
  from a work order time tracking movement (when a work order is started or
  finished).

* "Automatic Modification" is checked when the module fills in the
  "Check Out" of the attendance from a work order time tracking movement.

* Both fields are shown in the attendance list and form views, and the
  attendance search view has filters and "Group By" options for them.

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
