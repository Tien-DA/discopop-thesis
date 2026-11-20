# Mantevo HPCCG

This task packages the Mantevo HPCCG conjugate-gradient mini-application as a
serial baseline. It generates a 27-point finite-difference matrix on a
user-specified grid and runs a fixed number of CG iterations: `max_iter` is 150
and the tolerance is zero, so every run performs the same iterations. The
residual history and the final solution are the correctness reference. The
validator compares them with a roundoff tolerance, because parallel reductions
reorder floating-point sums.

Usage: `./build/test_HPCCG nx ny nz`
