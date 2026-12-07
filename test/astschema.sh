#!/bin/sh
#
#  special test that the JSON form of the syntax tree, plain and decorated,
#  conforms to tran/jcon-ast.schema.json, and that documents which do not
#  conform are caught (uses the same source file as the astjson test)

SCHEMA=../tran/jcon-ast.schema.json
T=astschematmp

rm -f astschema.out $T.* schemachk schemachk.zip
set -e
$JCONT $JCOPT -s schemachk.icn
cp astjson.icn $T.icn
$JCONT $JCOPT -s -a $T.icn
mv $T.json $T.plain.json
$JCONT $JCOPT -s -A $T.icn
mv $T.json $T.decorated.json

#  change 'sed expression' 'what it does'
N=0
change() {
    N=$((N+1))
    sed "$1" $T.decorated.json >$T.bad$N.json
    echo "$2:"
    ./schemachk $SCHEMA $T.bad$N.json | sed 's/^.*\.json: //'
}

(
./schemachk $SCHEMA $T.plain.json $T.decorated.json
change 's/"version":1,/"version":2,/'		'another version'
change 's/"revision":0,/"revision":1,/'		'another revision'
change '1,/"type":"Intlit",/s/"type":"Intlit",/"type":"Intlit","extra":1,/' \
						'an unknown member'
change '1,/"type":"While",/s/"type":"While",/"type":"Whilst",/' \
						'an unknown type of node'
change '1,/"used_as":"value"/s/"used_as":"value"/"used_as":"both"/' \
						'an unknown value'
change '1,/"line":/s/"line":\([0-9]*\)/"line":"\1"/' \
						'a string for a number'
change '1,/"id":/s/"id":"[a-z]*",//'		'a missing member'
) >astschema.out 2>&1
rm -f $T.* schemachk schemachk.zip
cmp astschema.std astschema.out
