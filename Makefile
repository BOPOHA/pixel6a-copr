.DEFAULT_GOAL := build
SHELL := /bin/bash
.SHELLFLAGS := -eu -o pipefail -c

dist ?= .fc45
jobs ?= 4
rpmbuild_flags ?=
top := $(CURDIR)/build/rpm
source := $(CURDIR)/build/linux-7.3.tar.xz
package ?= kernel-pixel6a
spec ?= packaging/$(package).spec
rpm_flags := --define '_topdir $(top)' --define '_sourcedir $(top)/SOURCES' \
	--define '_tmppath $(top)/TMP' --define 'dist $(dist)' \
	--define '_smp_build_ncpus $(jobs)' $(rpmbuild_flags)

.PHONY: build clean srpm sources native-wifi-source native-vendor-source
.PHONY: native-trusty-source
native-trusty-source: $(source)
	bash scripts/export-native-trusty-source.sh "$(if $(source_archive),$(source_archive),out/native-trusty-source.tar.xz)"
native-vendor-source: $(source)
	bash scripts/export-native-vendor-source.sh "$(if $(source_archive),$(source_archive),out/native-vendor-source.tar.xz)"

native-wifi-source: $(source)
	bash scripts/export-native-wifi-source.sh "$(if $(source_archive),$(source_archive),out/native-wifi-source.tar.xz)"

build: sources
	rpmbuild $(rpm_flags) --target aarch64 -bb $(spec)
	install -d out
	cp "$(top)"/RPMS/aarch64/$(package)-*.aarch64.rpm out/

srpm: sources
	rpmbuild $(rpm_flags) -bs $(spec)
	install -d out
	cp "$(top)"/SRPMS/$(package)-*.src.rpm out/

sources: $(source)
	echo '87363c24f10e06321eb362765521094e94471f6bff8bce2d6b3e40f39f004953  $(source)' | sha256sum --check
	install -d "$(top)/SOURCES" "$(top)/TMP"
	ln -f "$(source)" "$(top)/SOURCES/linux-7.3.tar.xz"
	install -m 0644 config/bluejay_defconfig patches/*.patch "$(top)/SOURCES/"
	install -m 0644 scripts/export-kernel-devel.sh "$(top)/SOURCES/"
	install -m 0644 tests/test-wifi-windows.py tests/test-wifi-msgbuf.py tests/test-wifi-join.py tests/test-wifi-dma.py "$(top)/SOURCES/"

$(source):
	install -d build
	curl --fail --location --retry 2 --output "$@.tmp" https://cdn.kernel.org/pub/linux/kernel/v7.x/linux-7.3.tar.xz
	echo '87363c24f10e06321eb362765521094e94471f6bff8bce2d6b3e40f39f004953  $@.tmp' | sha256sum --check
	mv "$@.tmp" "$@"

clean:
	$(RM) -r -- build/rpm out
