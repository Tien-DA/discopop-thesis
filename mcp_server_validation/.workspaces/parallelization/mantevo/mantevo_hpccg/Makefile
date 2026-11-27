.PHONY: all test clean

CXX ?= c++
OMP_FLAGS ?= $(shell if [ "$$(uname)" = Darwin ]; then echo "-Xpreprocessor -fopenmp -I/usr/local/opt/libomp/include -L/usr/local/opt/libomp/lib -lomp"; else echo "-fopenmp"; fi)

all: build/test_HPCCG

build/test_HPCCG: $(wildcard src/*.cpp) $(wildcard src/*.hpp)
	@mkdir -p build
	$(CXX) -O3 $(OMP_FLAGS) $(wildcard src/*.cpp) -o $@

test: all
	bash tests/test_parallelization.sh

clean:
	rm -rf build
