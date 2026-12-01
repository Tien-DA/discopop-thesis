.PHONY: all test clean

CC ?= cc
CXX ?= c++
OMP_FLAGS ?= $(shell if [ "$$(uname)" = Darwin ]; then echo "-Xpreprocessor -fopenmp -I/usr/local/opt/libomp/include -L/usr/local/opt/libomp/lib -lomp"; else echo "-fopenmp"; fi)

all: build/srad

build/srad: $(wildcard src/*.cpp) $(wildcard src/*.h) $(wildcard src/*.hpp)
	@mkdir -p build
	$(CXX) -O3 $(OMP_FLAGS) -DOUTPUT -Isrc $(wildcard src/*.cpp)  -o $@

test: all
	bash tests/test_parallelization.sh

clean:
	rm -rf build
