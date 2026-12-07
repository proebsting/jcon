#!/bin/sh
#
#  special test of JSON output of the abstract syntax tree

rm -f astjson.json astjson.out
$JCONT $JCOPT -a astjson.icn
set -e
mv astjson.json astjson.out
cmp astjson.std astjson.out
