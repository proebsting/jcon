#  Makefile for the Icon interpreter written in Icon (see README.md)
#
#  The translator in ../tran must have been built: its front end is
#  linked in.  "make" builds iconi and the library ieval.u1/.u2;
#  "make samples" builds the programs in samples;
#  "make test" runs the tests and the sample programs.

ICONT = icont
IFLAGS = -u -s

#  the files of the translator's front end, copied here so that a program
#  that says "link ieval" needs only this directory in IPATH
FRONT = ast ast_sem do_ops lexer parse preprocessor
FRONTU = $(FRONT:=.u1) $(FRONT:=.u2)

SAMPLES = samples/calc samples/select samples/tabulate samples/rules

all:	iconi

$(FRONTU):
	cp ../tran/$@ .

ieval.u2:	ieval.icn $(FRONTU)
	$(ICONT) $(IFLAGS) -c ieval.icn

iconi:	iconi.sh iconi.icx
	cp iconi.sh iconi
	chmod +x iconi

iconi.icx:	iconi.icn ieval.u2
	$(ICONT) $(IFLAGS) -o iconi.icx iconi.icn

samples:	$(SAMPLES)

$(SAMPLES):	ieval.u2
	IPATH=`pwd` $(ICONT) $(IFLAGS) -o $@ $@.icn

test:	all samples
	cd test; sh runtest

clean:
	rm -f *.u1 *.u2 iconi iconi.icx $(SAMPLES) test/*.out test/api
