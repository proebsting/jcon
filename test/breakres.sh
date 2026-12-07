#!/bin/sh
#
#  special test of break as an operand, compiled without the optimizer

rm -f breakres.out
set -e
$JCONT $JCOPT -P breakres.icn
./breakres </dev/null >breakres.out
cmp breakres.std breakres.out
