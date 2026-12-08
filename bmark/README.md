# jcon/bmark — Jcon benchmarks

This directory contains the five standard Icon benchmark programs from the
`tests/bench` directory of version 9.3 of Icon:
`concord`, `deal`, `ipxref`, `queens`, `rsg`.
The programs are unchanged, but the Makefile and scripts have been replaced.

These programs are supplemented by two additional long-running applications:
`tgrlink`, `benchmark`.

The standard benchmarks use `&time` to report CPU usage, but `&time` can only
report wall-clock time for jcont.  Consequently, we use times as reported
by the a C wrapper.  These times include run-time initialization, which puts
Jcon at a disadvantage compared to the previous method.  To partially
compensate, some program arguments and data files have been changed to yield
longer execution times.

```sh
make            # run the benchmarks
make report     # redisplay the most recent timings
make rerun      # rerun the timings
make clean      # clean up
```

To run the translator benchmark, run `make bmark` in the `tran` directory.
