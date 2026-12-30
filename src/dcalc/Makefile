# Builds the dcalc CLI and the core library (no CeTTa needed).
CC ?= gcc
# make predefines AR=ar; fall back to gcc-ar when plain ar is not on PATH.
AR := $(if $(shell command -v ar),ar,gcc-ar)
CFLAGS ?= -std=c11 -Wall -Wextra -O2
BUILD ?= ../../build/dcalc
OBJS = maprules.o families.o laws.o ops_mon.o rat.o ops_m7.o ops_m7_snapshot.o ops_m7_arith.o lp_exact.o graded.o ops_graded.o ops_refine.o ops_weakest.o ops_codes.o ops_approx.o ops_kernels.o sexp.o sha256.o registry_gen.o registry_beyond_gen.o registry.o admit.o binding.o api.o model.o ops_core.o obligations.o ops_req.o ops_induce.o ops_abs.o ops_dispatch.o records.o estimates.o ops_est.o bdd.o ops_sym.o stoch.o ops_nondet.o ops_contracts.o ops_hives.o ops_transfers.o ops_bpart.o ops_interp.o ops_stats.o ops_symbp.o ops_symimpl.o
all: $(BUILD)/dcalc $(BUILD)/libdcalc.a
$(BUILD)/%.o: %.c $(wildcard *.h)
	@mkdir -p $(BUILD)
	$(CC) $(CFLAGS) -c $< -o $@
$(BUILD)/libdcalc.a: $(addprefix $(BUILD)/,$(OBJS))
	$(AR) rcs $@ $^
$(BUILD)/dcalc: $(BUILD)/main.o $(BUILD)/libdcalc.a
	$(CC) $(CFLAGS) -o $@ $^ -lm
# M3 incrementality test (spec Lemma 4.17, Table 7); run by run_m3_gates.py neg 10-11.
$(BUILD)/m3_incremental: ../../tests/dcalc/m3_incremental.c $(BUILD)/libdcalc.a $(wildcard *.h) ops_sym.c
	$(CC) $(CFLAGS) -I. -o $@ $< $(BUILD)/libdcalc.a -lm
# M3 negative test 7: sampled clock-rate screen on the forty-bit ZeroMachine (review 1 F3).
$(BUILD)/screen_m3: ../../tests/dcalc/screen_m3.c $(BUILD)/libdcalc.a $(wildcard *.h) ops_sym.c
	$(CC) $(CFLAGS) -I. -o $@ $< $(BUILD)/libdcalc.a -lm
$(BUILD)/tv_m3: ../../tests/dcalc/tv_m3.c $(BUILD)/libdcalc.a $(wildcard *.h) ops_sym.c
	$(CC) $(CFLAGS) -I. -o $@ $< $(BUILD)/libdcalc.a -lm
tests: $(BUILD)/m3_incremental $(BUILD)/screen_m3 $(BUILD)/tv_m3
clean:
	rm -rf $(BUILD)
.PHONY: all clean tests
# D1: rat.c #includes qrat.c (one translation unit), so rebuild rat.o when qrat.c changes
$(BUILD)/rat.o: qrat.c
# WX-DPROC: stoch.c #includes stoch_dproc.c (one translation unit)
$(BUILD)/stoch.o: stoch_dproc.c
