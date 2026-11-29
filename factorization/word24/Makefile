CC ?= cc
CFLAGS ?= -O3 -std=c11 -Wall -Wextra -Wpedantic
BUILD ?= build
FLINT_CFLAGS := $(shell pkg-config --cflags flint 2>/dev/null)
FLINT_LIBS := $(shell pkg-config --libs flint 2>/dev/null)
KERNELS = factor24.c cofactor.c

all: $(BUILD)/bench $(BUILD)/verify

$(BUILD):
	mkdir -p $@

$(BUILD)/bench: bench.c $(KERNELS) factor24.h | $(BUILD)
	$(CC) $(CFLAGS) $(if $(FLINT_LIBS),-DHAVE_FLINT) $(FLINT_CFLAGS) bench.c $(KERNELS) -o $@ $(FLINT_LIBS)

$(BUILD)/verify: verify.c $(KERNELS) factor24.h | $(BUILD)
	$(CC) $(CFLAGS) verify.c $(KERNELS) -o $@

.PHONY: all
