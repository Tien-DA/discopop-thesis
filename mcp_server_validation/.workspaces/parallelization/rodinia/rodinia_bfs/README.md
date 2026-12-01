# Rodinia BFS

Level-synchronous breadth-first search from node 0. The cost (BFS depth) of every
node is written to `result.txt`.

Usage: `./build/bfs <num_threads> <graph file>`. The graph file lists the node count,
`start degree` per node, the source node, the edge count and `target cost` per edge.
The evaluator builds the program with the flags of the Makefile, runs it with 1 and 4 OpenMP workers on generated inputs, and compares the output with the upstream OpenMP reference.
