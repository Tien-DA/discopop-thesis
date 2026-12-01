# Mantevo miniFE

Implicit finite-element proxy application: assembles a 3D steady-state conduction
problem on a box of hexahedral elements and solves it with unpreconditioned CG.
The program prints the CG residual history and, with `verify_solution=1`, checks the
solution against the analytic solution. A YAML report is written to the working directory.

Usage: `./build/miniFE.x nx=<n> ny=<n> nz=<n> verify_solution=1`.
For 1 and 4 OpenMP workers the evaluator requires the initial residual of the
upstream OpenMP version (relative tolerance 1e-9), a final residual below 1e-10 and
a passing analytic-solution check. Intermediate CG residuals are not compared:
unpreconditioned CG amplifies the roundoff of reordered sums.
