#!/bin/sh
#
#  special test of compiling from a syntax tree saved as JSON
#  (saves the decorated tree of gener.icn, then builds and runs from that)

rm -f gener.json astread.json astread.out
set -e
$JCONT $JCOPT -A gener.icn
mv gener.json astread.json
$JCONT $JCOPT astread.json
rm astread.json
./astread </dev/null >astread.out
cmp astread.std astread.out
