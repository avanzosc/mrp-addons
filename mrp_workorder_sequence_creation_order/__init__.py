def _set_workorder_sequence_by_creation_order(env):
    env.cr.execute(
        """
        UPDATE mrp_workorder
           SET sequence = workorder_sequence.sequence
          FROM (
                SELECT id,
                       ROW_NUMBER() OVER (
                           PARTITION BY production_id
                           ORDER BY id
                       ) AS sequence
                  FROM mrp_workorder
               ) AS workorder_sequence
         WHERE mrp_workorder.id = workorder_sequence.id
        """
    )
