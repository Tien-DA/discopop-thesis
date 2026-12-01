# Rodinia Needleman-Wunsch (nw)

Global sequence alignment of two random sequences (fixed seed) with the BLOSUM62
matrix. The score matrix is processed in 16x16 blocks. The traceback is written to
`result.txt`.

Usage: `./build/needle <dimension, multiple of 16> <penalty> <num_threads>`. The evaluator builds the program with the flags of the Makefile, runs it with 1 and 4 OpenMP workers on generated inputs, and compares the output with the upstream OpenMP reference.
