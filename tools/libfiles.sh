#!/bin/sh
#
#  libfiles.sh -- list the Icon source files that the checks are run on:
#  the Icon program library and the tests of the Icon distribution.

. "$(dirname "$0")/env.sh"
for d in ipl/data ipl/gprocs ipl/gprogs ipl/procs ipl/progs \
	tests/bench tests/general tests/special; do
    ls "$ICONLIB"/$d/*.icn
done
