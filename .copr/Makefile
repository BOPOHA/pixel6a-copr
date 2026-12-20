.PHONY: srpm
DNF ?= dnf
repo := $(abspath $(dir $(lastword $(MAKEFILE_LIST)))/..)
spec ?= $(repo)/packaging/kernel-pixel6a.spec
package := $(basename $(notdir $(spec)))

srpm:
	test -n "$(outdir)"
	$(DNF) install -y curl make rpm-build
	$(MAKE) -C "$(repo)" srpm package="$(package)" spec="$(spec)"
	install -d "$(outdir)"
	install -m 0644 "$(repo)"/out/$(package)-*.src.rpm "$(outdir)/"
