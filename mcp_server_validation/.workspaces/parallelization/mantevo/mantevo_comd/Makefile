.PHONY: all test clean

CC ?= cc
CXX ?= c++
OMP_FLAGS ?= $(shell if [ "$$(uname)" = Darwin ]; then echo "-Xpreprocessor -fopenmp -I/usr/local/opt/libomp/include -L/usr/local/opt/libomp/lib -lomp"; else echo "-fopenmp"; fi)

all: build/CoMD

build/CoMD: $(wildcard src/*.c) $(wildcard src/*.h) $(wildcard src/*.hpp)
	@mkdir -p build
	$(CC) -O3 $(OMP_FLAGS) -std=c99 -DDOUBLE -Isrc $(wildcard src/*.c) -lm -o $@

test: all
	bash tests/test_parallelization.sh

clean:
	rm -rf build
