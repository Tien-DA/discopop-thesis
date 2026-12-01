# Mantevo CoMD

Classical molecular dynamics of an FCC copper lattice with the Lennard-Jones
potential, using link cells. The program prints the total, potential and kinetic
energy and the temperature every `printRate` steps and checks that no atoms are lost.

Usage: `./build/CoMD -x <nx> -y <ny> -z <nz> -N <steps> -n <printRate>` (see `--help`).
The evaluator compares the energy table and the initial/final energies with the
upstream OpenMP version (relative tolerance 1e-8) for 1 and 4 OpenMP workers.
