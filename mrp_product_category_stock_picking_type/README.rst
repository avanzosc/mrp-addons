.. image:: https://img.shields.io/badge/licence-AGPL--3-blue.svg
    :target: https://www.gnu.org/licenses/agpl-3.0-standalone.html
    :alt: License: AGPL-3

==================================
MRP Product Category Stock Picking Type
==================================

Adds the bill of material product category to operations.

It also adds a default manufacturing operation type to product categories. If
the bill of materials has no operation type, the manufacturing order uses the
one configured on the product category. The bill of materials operation type
has priority.

Usage
=====

#. Open a product category.
#. Select a manufacturing operation type.
#. Create a manufacturing order for a product in that category.
#. If the bill of materials has no operation type, the category operation type
   is used.

Bug Tracker
===========

Bugs are tracked on `GitHub Issues
<https://github.com/avanzosc/mrp-addons/issues>`_. Please check if your issue has already been reported.  
If not, providing detailed feedback helps us fix it faster.

Do not contact contributors directly for support.

Credits
=======

Contributors
------------

* Ane Gurruchaga <aneavanzosc@gmail.com>
* Ana Juaristi <anajuaristi@avanzosc.es>
