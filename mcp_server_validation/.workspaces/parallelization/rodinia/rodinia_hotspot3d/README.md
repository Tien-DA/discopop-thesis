# Rodinia HotSpot3D

3D transient thermal simulation: a 7-point stencil over a `size x size x layers` grid,
followed by a serial check solver whose difference is printed as `Accuracy`.

Usage: `./build/3D <rows/cols> <layers> <iterations> <powerFile> <tempFile> <outputFile>`.
Inputs have one value per line. The evaluator builds the program with the flags of the Makefile, runs it with 1 and 4 OpenMP workers on generated inputs, and compares the output with the upstream OpenMP reference.
