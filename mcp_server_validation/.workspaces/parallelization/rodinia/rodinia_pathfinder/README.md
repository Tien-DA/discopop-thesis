# Rodinia PathFinder

Dynamic programming over a `rows x cols` grid of random weights (fixed seed): each
cell of the next row adds its weight to the minimum of its three neighbours in the
previous row.

Usage: `./build/pathfinder <cols> <rows>`. The program prints the first input row
and the final row of minimum path costs. The evaluator builds the program with the flags of the Makefile, runs it with 1 and 4 OpenMP workers on generated inputs, and compares the output with the upstream OpenMP reference.
