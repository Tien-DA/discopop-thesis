.PHONY: all test clean

CC ?= cc
CXX ?= c++
OMP_FLAGS ?= $(shell if [ "$$(uname)" = Darwin ]; then echo "-Xpreprocessor -fopenmp -I/usr/local/opt/libomp/include -L/usr/local/opt/libomp/lib -lomp"; else echo "-fopenmp"; fi)

all: build/miniFE.x

build/miniFE.x: $(wildcard src/*.cpp) $(wildcard src/utils/*.cpp) $(wildcard src/*.h) $(wildcard src/*.hpp) $(wildcard src/utils/*.h) $(wildcard src/utils/*.hpp)
	@mkdir -p build
	$(CXX) -O3 $(OMP_FLAGS) -DMINIFE_SCALAR=double -DMINIFE_LOCAL_ORDINAL=int -DMINIFE_GLOBAL_ORDINAL=int -DMINIFE_CSR_MATRIX -Isrc -Isrc/utils -Isrc/fem $(wildcard src/*.cpp) $(wildcard src/utils/*.cpp)  -o $@

test: all
	bash tests/test_parallelization.sh

clean:
	rm -rf build
