.. image:: https://img.shields.io/badge/licence-AGPL--3-blue.svg
    :target: http://www.gnu.org/licenses/agpl-3.0-standalone.html
    :alt: License: AGPL-3

=========================
MRP productivity employee
=========================

* In "Department" new field "Production Depart".
* In "Work Center new field "Employees".
* In "Employees" new field "Work Centers".
* In "Workcenter Productivity" new field "Employee".

* When a work order is started, stopped, or ended, call a wizard to enter the
  employee. Only employees who are associated with the work center associated
  with the "Work Order", and employees whose department is marked as
  "Production Dept.", can be selected.

* When a work order is finished and all its time tracking records already have
  an "End Date" (or the work order has no time tracking records), the wizard
  does not ask for the employee or the "Amount to be communicated to WO".
  Pressing "Finish" finishes the work order directly.

* New menu option "Manufacturing > Operations > Time Tracking", placed after
  "Work Orders". It opens a wizard where an employee must be entered. After
  pressing "Accept", a list of "Workcenter Productivity" records is shown
  with the open time records of that employee (records whose "End Date" is
  empty).

* In this list, the "Reported Amount" field is shown, and each line with a
  work order has a "Mark as Done" button. This button opens the same wizard
  used to finish a work order, with the work order and the employee already
  filled in, so the user only has to enter the reported amount. The time
  record is closed, and if no other employee is still working on the work
  order, the work order is finished too.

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
