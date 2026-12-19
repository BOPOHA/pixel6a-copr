.PHONY: srpm
DNF ?= dnf

srpm:
	test -n "$(outdir)"
	$(DNF) install -y curl make rpm-build
	$(MAKE) -f Makefile srpm
	install -d "$(outdir)"
	install -m 0644 out/*.src.rpm "$(outdir)/"
