This module extends the Manufacturing module to track the estimated and real costs of manufacturing orders.

It adds the following cost fields to manufacturing orders:

- **Estimated Material Cost**: Sum of the *Estimated Cost* of all raw material moves (``product_uom_qty * price_unit_cost``).
- **Real Material Cost**: Sum of the *Cost* of all raw material moves (the sum of the costs of their move lines).
- **Estimated Work Cost**: Sum of ``costs_hour * (duration_expected / 60)`` for all work orders.
- **Real Work Cost**: Sum of ``costs_hour * (duration / 60)`` for all work orders.
- **Estimated Manufacturing Cost**: Estimated Material Cost + Estimated Work Cost.
- **Real Manufacturing Cost**: Real Material Cost + Real Work Cost.
- **Cost Unit Price**: Real Manufacturing Cost divided by the quantity being produced (``qty_producing``).

The costs of the raw material moves are provided by the ``stock_move_cost`` module.

When a manufacturing order is marked as done, its real manufacturing cost is used to update:

- The *Cost Unit Price* of the finished stock moves: real cost divided by the quantity of the move.
- The purchase price of the production lot, if there is one: real cost divided by the quantity being produced.

Costs are only shown to users with permission to see product costs. For other users, they are also hidden in the *BoM Overview* and in the *Manufacturing Order Overview*, both on screen and in the PDF reports.)
