#. Go to *Manufacturing > Operations > Manufacturing Orders* and open or create a manufacturing order.
#. In the components list, you can optionally show the columns *Cost Unit Price*, *Estimated Cost* and *Cost* for each raw material move.
#. In the work orders tab, you can optionally show *Cost per hour*, *Estimated Cost* and *Real Cost* for each operation.
#. Above the tabs, the manufacturing order form shows *Estimated Manufacturing Cost*, *Real Manufacturing Cost* and *Cost Unit Price*.
#. The list of manufacturing orders shows those same fields. You can optionally add the estimated and real costs of materials and work.
#. When the manufacturing order is completed, the real cost is automatically propagated to the finished product moves and to the production lot (if any).

Keep in mind that:

- The estimated material cost of a component is zero until the component has a reserved or consumed quantity with a cost.
- The work costs of an operation are zero until the operation is finished, because Odoo sets its cost per hour from the work center at that moment.
- The costs of the manufacturing orders that already exist are not calculated when the module is installed.
