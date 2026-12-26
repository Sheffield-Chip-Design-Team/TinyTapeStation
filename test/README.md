# Tests

[cocotb](https://docs.cocotb.org/en/stable/) tests on Icarus Verilog **12 or earlier** (version 13 rejects a signal used above its declaration). `top/` tests the whole chip, and `unit/` has one directory per module.

```sh
pip install -r requirements.txt
make                                      # the whole chip, then every unit
make TESTBENCH=ppu                        # one unit: apu, collector, ppu, receiver, sync
make TESTBENCH=top                        # the whole chip only
./run_tests sim                           # the same, through the runner script
./run_tests regress -runs 5 -width 4      # repeated random runs in parallel
```

Each test writes its log to `<its directory>/sim/latest.log`. Start tests from this directory: the units take their settings from this Makefile.

## Add a unit test

`./create_test -h` shows how to make one for a new module. It creates a directory in `unit/` with a wrapper and a Python file. Fill those in, and `make` finds the test by itself.

## Test the finished layout

Harden the project, copy its gate-level netlist here as `gate_level_netlist.v`, and run `make GATES=yes`. The `gds` workflow does this automatically.
