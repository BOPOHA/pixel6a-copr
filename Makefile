# SPDX-License-Identifier: MIT
.DEFAULT_GOAL := build
SHELL := /bin/bash
.SHELLFLAGS := -eu -o pipefail -c

dist ?= .fc45
jobs ?= 4
rpmbuild_flags ?=
top := $(CURDIR)/build/rpm
source := $(CURDIR)/build/linux-7.3.tar.xz
package ?= kernel-pixel6a
kernel_source := $(source)
ifneq ($(filter pixel6a-boot-support pixel6a-runtime pixel6a-runtime-modules,$(package)),)
kernel_source :=
endif
spec ?= drivers/$(package)/$(package).spec
COPR ?= copr-cli
copr_project ?= vorona/pixel6a-copr
copr_ref ?= main
copr_url ?= https://github.com/BOPOHA/pixel6a-copr.git
copr_chroot ?= fedora-45-aarch64
copr_specs := $(wildcard drivers/*/*.spec)
copr_packages := $(basename $(notdir $(copr_specs)))
rpm_flags := --define '_topdir $(top)' --define '_sourcedir $(top)/SOURCES' \
	--define '_tmppath $(top)/TMP' --define 'dist $(dist)' \
	--define '_smp_build_ncpus $(jobs)' $(rpmbuild_flags)

.PHONY: build clean srpm sources native-vendor-source
.PHONY: native-trusty-source
.PHONY: copr-sync copr-build copr-build-all
copr-sync:
	bash scripts/sync-copr.sh "$(copr_project)" "$(copr_ref)" "$(copr_url)" "$(COPR)"

copr-build: copr-sync
	@test -f "drivers/$(package)/$(package).spec"
	$(COPR) build-package --name "$(package)" "$(copr_project)" \
		-r "$(copr_chroot)" --nowait

copr-build-all: copr-sync
	for name in kernel-pixel6a $(filter-out kernel-pixel6a,$(copr_packages)); do \
		$(COPR) build-package --name "$$name" "$(copr_project)" \
			-r "$(copr_chroot)"; \
	done

native-trusty-source: $(source)
	bash scripts/export-native-trusty-source.sh "$(if $(source_archive),$(source_archive),out/native-trusty-source.tar.xz)"
native-vendor-source: $(source)
	bash scripts/export-native-vendor-source.sh "$(if $(source_archive),$(source_archive),out/native-vendor-source.tar.xz)"

build: sources
	rpmbuild $(rpm_flags) --target aarch64 -bb $(spec)
	install -d out
	cp "$(top)"/RPMS/*/$(package)-*.rpm out/

srpm: sources
	rpmbuild $(rpm_flags) -bs $(spec)
	install -d out
	cp "$(top)"/SRPMS/$(package)-*.src.rpm out/

sources: $(kernel_source)
	if [[ -n "$(kernel_source)" ]]; then echo '87363c24f10e06321eb362765521094e94471f6bff8bce2d6b3e40f39f004953  $(source)' | sha256sum --check; fi
	rm -rf -- "$(top)/SOURCES"
	install -d "$(top)/SOURCES" "$(top)/TMP"
	if [[ -n "$(kernel_source)" ]]; then ln -f "$(source)" "$(top)/SOURCES/linux-7.3.tar.xz"; fi
	bash scripts/stage-sources.sh "$(spec)" "$(top)/SOURCES" "$(top)/TMP"

$(source):
	install -d build
	curl --fail --location --retry 2 --output "$@.tmp" https://cdn.kernel.org/pub/linux/kernel/v7.x/linux-7.3.tar.xz
	echo '87363c24f10e06321eb362765521094e94471f6bff8bce2d6b3e40f39f004953  $@.tmp' | sha256sum --check
	mv "$@.tmp" "$@"

clean:
	@printf 'Remove all output and RPM build files.\n'
	rm -rf -- "$(CURDIR)/out" "$(CURDIR)/build"
	@test ! -e "$(CURDIR)/out" && test ! -e "$(CURDIR)/build"
