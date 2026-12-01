# Rodinia lavaMD

Particle potential and relocation inside a 3D space of `boxes1d^3` boxes with 100
particles each. Forces are written to `result.txt` (built with `-DOUTPUT`).

Usage: `./build/lavaMD -cores <threads> -boxes1d <boxes per dimension>`. The evaluator builds the program with the flags of the Makefile, runs it with 1 and 4 OpenMP workers on generated inputs, and compares the output with the upstream OpenMP reference.
