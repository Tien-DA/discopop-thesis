ifeq ($(origin CC), default)
CC := clang
endif
CC ?= clang
CFLAGS ?= -std=c11 -O0 -g -fopenmp=libomp
SOURCE := src/DRB082-declared-in-func-orig-yes.c
REFERENCE := tests/reference/DRB083-declared-in-func-orig-no.c

.PHONY: all test clean

all: build/app

build/app: $(SOURCE)
	mkdir -p build
	$(CC) $(CFLAGS) $< -o $@

test:
	CC=$(CC) bash tests/test_race.sh "$(SOURCE)" "$(REFERENCE)"

clean:
	rm -rf build
