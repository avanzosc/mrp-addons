.. image:: https://img.shields.io/badge/licence-AGPL--3-blue.svg
    :target: http://www.gnu.org/licenses/agpl-3.0-standalone.html
    :alt: License: AGPL-3

=====================
Mrp production parent
=====================

* In production new field "Production Parent".
* Child productions inherit the sale line (and so the sale order, customer and
  commitment date) of their parent. Later changes of the parent's sale line are
  propagated to the children, except to those linked to a different sale line.
* When the module is installed, existing productions are linked to their parent
  and to their sale line, as long as the latter can be identified unambiguously.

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
