# SPDX-License-Identifier: MIT
.DEFAULT_GOAL := build
SHELL := /bin/bash
.SHELLFLAGS := -eu -o pipefail -c

dist ?= .fc45
jobs ?= 4
rpmbuild_flags ?=
top := $(CURDIR)/build/rpm
source_url := https://cdn.kernel.org/pub/linux/kernel/v7.x/linux-7.3.tar.xz
source_sha256 := 87363c24f10e06321eb362765521094e94471f6bff8bce2d6b3e40f39f004953
ifeq ($(package),pixel6a-gstreamer-v4l2)
source_url := https://gstreamer.freedesktop.org/src/gst-plugins-good/gst-plugins-good-1.28.10.tar.xz
source_sha256 := 1d5b4eadb355abebc73007431040802697331f50800b301369dcdbe1435ecd80
endif
ifeq ($(package),pixel6a-libcamera)
source_url := https://github.com/libcamera-org/libcamera/archive/refs/tags/v0.7.2.tar.gz
source_sha256 := edc431e93c5a4030480a0784300486507662fa0bce910e203a5643861828528f
endif
source := $(CURDIR)/build/$(if $(filter pixel6a-libcamera,$(package)),libcamera-0.7.2.tar.gz,$(notdir $(source_url)))
package ?= kernel-pixel6a
kernel_source := $(source)
ifneq ($(filter pixel6a-boot-support pixel6a-runtime pixel6a-runtime-modules pixel6a-camera pixel6a-rtc pixel6a-vibration pixel6a-gnss pixel6a-modem,$(package)),)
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
	python3 scripts/build-copr.py "$(copr_project)" "$(copr_chroot)" "$(COPR)"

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
	if [[ -n "$(kernel_source)" ]]; then echo '$(source_sha256)  $(source)' | sha256sum --check; fi
	rm -rf -- "$(top)/SOURCES"
	install -d "$(top)/SOURCES" "$(top)/TMP"
	if [[ -n "$(kernel_source)" ]]; then ln -f "$(source)" "$(top)/SOURCES/$(notdir $(source))"; fi
	bash scripts/stage-sources.sh "$(spec)" "$(top)/SOURCES" "$(top)/TMP"

$(source):
	install -d build
	curl --fail --location --retry 2 --output "$@.tmp" "$(source_url)"
	echo '$(source_sha256)  $@.tmp' | sha256sum --check
	mv "$@.tmp" "$@"

clean:
	@printf 'Remove all output and RPM build files.\n'
	rm -rf -- "$(CURDIR)/out" "$(CURDIR)/build"
	@test ! -e "$(CURDIR)/out" && test ! -e "$(CURDIR)/build"
