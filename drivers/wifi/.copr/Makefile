.PHONY: srpm
DNF ?= dnf

srpm:
	test -n "$(outdir)"
	$(DNF) install -y curl make rpm-build
	$(MAKE) -C ../.. srpm package=pixel6a-wifi
	install -d "$(outdir)"
	install -m 0644 ../../out/pixel6a-wifi-*.src.rpm "$(outdir)/"
