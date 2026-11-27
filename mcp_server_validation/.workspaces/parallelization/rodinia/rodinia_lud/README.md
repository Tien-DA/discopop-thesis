# Rodinia LUD

This task packages the Rodinia LU decomposition base implementation as a serial
baseline. The factorization is an in-place Doolittle decomposition without
pivoting, so the input matrix must be diagonally dominant. Its loops update
independent matrix elements, so an OpenMP version can reproduce the serial
single-precision results exactly. The validator compares the complete `-v`
dump of the factorization.

Usage: `./build/lud_base -i <matrix file>`, where the file starts with the
dimension followed by the rows.
