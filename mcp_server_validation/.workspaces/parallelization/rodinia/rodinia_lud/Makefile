.PHONY: all test clean

CC ?= cc
OMP_FLAGS ?= $(shell if [ "$$(uname)" = Darwin ]; then echo "-Xpreprocessor -fopenmp -I/usr/local/opt/libomp/include -L/usr/local/opt/libomp/lib -lomp"; else echo "-fopenmp"; fi)

all: build/lud_base

build/lud_base: src/lud.c src/lud_base.c src/common.c src/common.h
	@mkdir -p build
	$(CC) -O3 $(OMP_FLAGS) src/lud.c src/lud_base.c src/common.c -lm -o $@

test: all
	bash tests/test_parallelization.sh

clean:
	rm -rf build
