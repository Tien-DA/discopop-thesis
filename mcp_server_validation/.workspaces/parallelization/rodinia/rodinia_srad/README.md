# Rodinia SRAD v2

Speckle reducing anisotropic diffusion on a random image (fixed seed). With
`-DOUTPUT` (set in the Makefile) the final image is printed with five decimals.

Usage: `./build/srad <rows> <cols> <y1> <y2> <x1> <x2> <threads> <lambda> <iterations>`
(rows and cols multiples of 16). The evaluator builds the program with the flags of the Makefile, runs it with 1 and 4 OpenMP workers on generated inputs, and compares the output with the upstream OpenMP reference. Values may differ by single-precision
roundoff (relative/absolute tolerance 1e-4).
