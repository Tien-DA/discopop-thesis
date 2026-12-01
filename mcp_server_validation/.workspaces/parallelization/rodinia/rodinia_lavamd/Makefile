.PHONY: all test clean

CC ?= cc
CXX ?= c++
OMP_FLAGS ?= $(shell if [ "$$(uname)" = Darwin ]; then echo "-Xpreprocessor -fopenmp -I/usr/local/opt/libomp/include -L/usr/local/opt/libomp/lib -lomp"; else echo "-fopenmp"; fi)

all: build/lavaMD

build/lavaMD: $(wildcard src/*.c) $(wildcard src/kernel/*.c) $(wildcard src/util/num/*.c) $(wildcard src/util/timer/*.c) $(wildcard src/*.h) $(wildcard src/*.hpp) $(wildcard src/kernel/*.h) $(wildcard src/kernel/*.hpp) $(wildcard src/util/num/*.h) $(wildcard src/util/num/*.hpp) $(wildcard src/util/timer/*.h) $(wildcard src/util/timer/*.hpp)
	@mkdir -p build
	$(CC) -O3 $(OMP_FLAGS) -DOUTPUT -Isrc $(wildcard src/*.c) $(wildcard src/kernel/*.c) $(wildcard src/util/num/*.c) $(wildcard src/util/timer/*.c) -lm -o $@

test: all
	bash tests/test_parallelization.sh

clean:
	rm -rf build
