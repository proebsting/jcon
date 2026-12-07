#!/bin/sh
#
#  special test of the errors that the ast_sem translator phase reports

try() {
    echo "--- $1"
    printf '%s\n' "procedure main()" "   local e" "   $1" "end" >semerrtmp.icn
    $JCONT $JCOPT -c semerrtmp.icn 2>&1
    echo "exit status $?"
}

(
try 'next'
try 'break'
try 'while e do { e := 1; break break }'
try 'e := create return'
try 'e := create fail'
try 'e := create suspend 1'
try 'e := create { e := create 1; return }'
try 'e := write{1, return}'
# these are valid
try 'while e do { e := create break; next }'
try 'e := create 1; return e'
try 'repeat while e do break break'
) >semerr.out
rm -f semerrtmp.icn semerrtmp.zip
cmp semerr.std semerr.out
