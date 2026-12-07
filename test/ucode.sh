#!/bin/sh
#
#  special test of ucode generation
#
#  Translates each program below to ucode with jcont -b, links it with
#  icont, runs it under Icon, and checks its output against the usual
#  expected output.  The programs are the tests whose expected output is
#  the same under Icon as under Jcon.
#
#  This needs icont; without it the test is skipped.

PROGRAMS="
    args arith augment btrees case center coerce collate concord cset
    cxprimes diffwrds endetab errkwds evalx every fncs1 geddump gener
    genqueen htprep image iobig kross large left level lexcmp map
    mathfunc meander mffsol mindfa misc numeric others parse prefix
    primes profsum proto queens radix random recogn record right roman
    scan scan1 scan2 scanexit sets sieve sorting statics string string1
    subjpos table tgrlink trim wordcnt
"

if command -v icont >/dev/null 2>&1; then
    :
else
    echo "   icont not found; ucode test skipped"
    exit 0
fi

rm -f ucode.out utmp utmp.out
for P in $PROGRAMS; do
    RESULT=ok
    if $JCONT $JCOPT -b $P.icn 2>utmp.err && icont -s -o utmp $P.u2 2>>utmp.err
    then
	if [ -r $P.dat ]; then
	    ./utmp $P.dat <$P.dat >utmp.out 2>>utmp.err
	else
	    ./utmp </dev/null >utmp.out 2>>utmp.err
	fi
	cmp -s $P.std utmp.out || RESULT="wrong output"
    else
	RESULT="did not translate and link"
    fi
    echo "$P: $RESULT" >>ucode.out
    rm -f utmp utmp.out $P.u1 $P.u2
done
rm -f utmp.err
cmp ucode.std ucode.out
