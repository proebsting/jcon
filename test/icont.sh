#!/bin/sh
#
#  special test of agreement with icont
#
#  Each file of the directory icont is a small program that once showed a
#  difference between Jcon's translator and icont, the translator of
#  Icon: in what the two accept, or in the ucode they write.  The comment
#  at the head of each file says what.  This translates each with
#  "icont -c" and with "jcont -b" and checks that both reject it, or that
#  both accept it and write the same .u1 and .u2 files, byte for byte.
#  The few differences that remain are listed in icont.std.
#
#  This needs icont; without it the test is skipped.

if command -v icont >/dev/null 2>&1; then
    :
else
    echo "   icont not found; icont test skipped"
    exit 0
fi

HERE=`pwd`
case $JCONT in
    /*)	J=$JCONT;;
    *)	J=$HERE/$JCONT;;
esac
T=$HERE/icont.tmp
rm -rf $T icont.out
for F in icont/*.icn; do
    B=`basename $F .icn`
    mkdir -p $T/i $T/j
    cp $F $T/i/$B.icn
    cp $F $T/j/$B.icn
    (cd $T/i; icont -c -s $B.icn >/dev/null 2>&1)
    RI=$?
    (cd $T/j; $J $JCOPT -b $B.icn >/dev/null 2>out)
    RJ=$?
    if grep "Run-time error" $T/j/out >/dev/null; then
	RESULT="jcont failed with a run-time error"
    elif [ $RI != 0 -a $RJ != 0 ]; then
	RESULT="same (both reject)"
    elif [ $RI != 0 ]; then
	RESULT="DIFFERENT: icont rejects, jcont accepts"
    elif [ $RJ != 0 ]; then
	RESULT="DIFFERENT: icont accepts, jcont rejects"
    elif cmp -s $T/i/$B.u1 $T/j/$B.u1 && cmp -s $T/i/$B.u2 $T/j/$B.u2; then
	RESULT="same (identical ucode)"
    else
	RESULT="DIFFERENT: ucode differs"
    fi
    echo "$B: $RESULT" >>icont.out
    rm -rf $T
done
cmp icont.std icont.out
