# SRPM for Copr's "make srpm" build method. Copr runs:
#   make -f <clone>/.copr/Makefile srpm outdir=<dir> spec=<path to fedora/openni2.spec>
# Locally:
#   make -f .copr/Makefile srpm
# rpmbuild downloads Source0 (the upstream tarball) next to the spec; the
# patches and the udev rule are already there.

spec ?= fedora/openni2.spec
outdir ?= $(srcdir)/srpm
srcdir := $(abspath $(dir $(spec)))

.PHONY: srpm
srpm:
	if command -v dnf >/dev/null && [ "$$(id -u)" = 0 ]; then dnf -y install rpm-build curl; fi
	mkdir -p "$(outdir)"
	rpmbuild -bs "$(spec)" \
	    --define "_sourcedir $(srcdir)" \
	    --define "_srcrpmdir $(outdir)" \
	    --define "_disable_source_fetch 0"
