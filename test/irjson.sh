#!/bin/sh
#
#  special test of the JSON form of the intermediate representation:
#  that it conforms to tran/jcon-ir.schema.json, that reading it back
#  loses nothing, that a program can be built from it, and that documents
#  which are not acceptable are refused

SCHEMA=../tran/jcon-ir.schema.json
T=irjsontmp
JTRAN=${JCONT%jcont}jtran
export BLKSIZE=6000000 STRSIZE=1000000 COEXPSIZE=1000000

rm -f irjson.out $T* schemachk schemachk.zip
set -e
$JCONT $JCOPT -s schemachk.icn
cp nextctl.icn $T.icn

# try 'what it shows' command...	run a command that should fail
try() {
    echo "$1:"
    shift
    if "$@" 2>&1 | sed 's/^.*\.json: //'; then :; fi
}

(
# optimized (even when the tests are run with -P), and built from the JSON
$JCONT $(echo "$JCOPT" | sed 's/ -P//') -s -i $T.icn
cp $T.json $T.opt.json
$JCONT $JCOPT -s $T.json
./$T | cmp - nextctl.std && echo "optimized IR: the program built from it runs"
rm -f $T $T.zip

# not optimized, and optimized when it is read
$JCONT $JCOPT -s -P -i $T.icn
cp $T.json $T.unopt.json
$JCONT $JCOPT -s $T.json
./$T | cmp - nextctl.std && echo "unoptimized IR: the program built from it runs"
rm -f $T $T.zip

./schemachk $SCHEMA $T.opt.json $T.unopt.json | sed "s/$T\.//"

# written, read and written again
for k in opt unopt; do
    $JTRAN json_ir $T.$k.json : ir_json -out:$T.again.json
    cmp $T.$k.json $T.again.json && echo "$k: unchanged by reading and writing"
done

# the optimizer leaves optimized procedures alone
$JTRAN json_ir $T.opt.json : optim -O : ir_json -out:$T.again.json
cmp $T.opt.json $T.again.json && echo "opt: not optimized twice"

# documents that are refused
sed 's/"version":1,/"version":2,/' $T.opt.json >$T.bad1.json
try 'another version' $JTRAN json_ir $T.bad1.json
sed '1,/"type":"Goto",/s/"type":"Goto",/"type":"Goto","extra":1,/' \
    $T.opt.json >$T.bad2.json
try 'an unknown member' $JTRAN json_ir $T.bad2.json
# (where the first Goto is depends on how the translator was built)
try 'an unknown member, to the schema' ./schemachk $SCHEMA $T.bad2.json |
    sed 's/List\[[0-9]*\]/List[N]/g'
sed 's/"revision":0,/"revision":1,/' $T.bad2.json >$T.bad3.json
$JTRAN json_ir $T.bad3.json : ir_json -out:$T.again.json
cmp $T.opt.json $T.again.json &&
    echo "a later revision: the unknown member is ignored"
sed '1,/"type":"Goto",/s/"type":"Goto",/"type":"Gotoo",/' $T.opt.json >$T.bad4.json
try 'an unknown instruction' $JTRAN json_ir $T.bad4.json
$JCONT $JCOPT -s -a $T.icn
try 'a syntax tree' $JTRAN json_ir $T.json
cp $T.opt.json $T.json
try 'ucode from IR' $JCONT $JCOPT -s -b $T.json
) >irjson.out
rm -f $T* schemachk schemachk.zip
cmp irjson.std irjson.out
