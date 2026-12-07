#!/bin/sh
#
#  special test of JSON output of the abstract syntax tree

rm -f astjson.json astjson.out astjsontmp.*
$JCONT $JCOPT -a astjson.icn
set -e
mv astjson.json astjson.out
cmp astjson.std astjson.out

#  a file with a syntax error must leave no JSON behind, not even an old one
printf '%s\n' "procedure main()" "end" "procedure p(" >astjsontmp.icn
echo stale >astjsontmp.json
if $JCONT $JCOPT -a astjsontmp.icn 2>/dev/null; then exit 1; fi
test ! -f astjsontmp.json
$JCONT $JCOPT -A astjsontmp.icn 2>/dev/null && exit 1
test ! -f astjsontmp.json
rm -f astjsontmp.icn
