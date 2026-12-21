# SPDX-License-Identifier: MIT
.PHONY: srpm
DNF ?= dnf
repo := $(abspath $(dir $(lastword $(MAKEFILE_LIST)))/..)
spec ?= $(repo)/drivers/kernel-pixel6a/kernel-pixel6a.spec
package := $(basename $(notdir $(spec)))
package_spec := $(repo)/drivers/$(package)/$(package).spec

srpm:
	test -n "$(outdir)"
	$(DNF) install -y curl make rpm-build
	$(MAKE) -C "$(repo)" srpm package="$(package)" spec="$(package_spec)"
	install -d "$(outdir)"
	install -m 0644 "$(repo)"/out/$(package)-*.src.rpm "$(outdir)/"
