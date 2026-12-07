#!/bin/sh
#
#  special test of semantic decoration of the abstract syntax tree
#  (uses the same source file as the astjson test)

rm -f astjson.json astsem.out
$JCONT $JCOPT -A astjson.icn
set -e
mv astjson.json astsem.out
cmp astsem.std astsem.out
