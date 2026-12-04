# Managed Azure DocumentDB (with MongoDB compatibility): filters versus sort order

`python3 -m unittest discover -s testing/scenarios/managed-sort-guidance/tests` reads the shipped rules. It checks the index candidates in the cookbook's ordinary filter/sort examples and guards against the previously shipped sort-elimination claims. It needs no database, Git history, network or model. It does not measure a query plan or a generated answer.
