# SPDX-License-Identifier: Apache-2.0

%global commit      3b787cc8b06e4129d1c5d7daf99e04413ac42266
%global shortcommit 3b787cc
%global soversion   0

Name:           openni2
Version:        2.2.0.33
Release:        5.git%{shortcommit}%{?dist}
Summary:        Open Natural Interaction 2 runtime for depth sensors

# OpenNI2 and XnLib are Apache-2.0. The bundled libjpeg 6b is removed in
# %%prep and the system libjpeg-turbo is used instead.
License:        Apache-2.0
# Mirror of https://github.com/structureio/OpenNI2, the community OpenNI2 tree
# Structure (formerly Occipital) has maintained since PrimeSense closed the
# original project; kept so the source stays available.
URL:            https://github.com/mwprado/OpenNI2
Source0:        %{url}/archive/%{commit}/OpenNI2-%{commit}.tar.gz
Source1:        60-openni2.rules

# Orbbec Astra Pro support in the open PS1080 driver.  The depth sensor speaks
# the PS1080 host protocol over bulk endpoints with 11-bit packed depth, all
# already implemented here; only its USB id was missing.
Patch0:         0001-PS1080-recognise-the-Orbbec-Astra-Pro-depth-sensor-2.patch
# System layout: OpenNI.ini under /etc and a versioned soname.
Patch1:         0002-Core-fall-back-to-a-system-wide-OpenNI.ini.patch
Patch2:         0003-Core-give-libOpenNI2-the-soname-libOpenNI2.so.0-on-L.patch
# Independent implementation of the depth speckle filter that Orbbec's vendor
# driver applies to Astra sensors; automatic for USB vendor 2bc5 and
# configurable in /etc/openni2/PS1080.ini.
Patch3:         0004-PS1080-optional-depth-speckle-filter-automatic-for-O.patch
# Link the system libjpeg (libjpeg-turbo) instead of the bundled 6b copy.
Patch4:         0005-Build-against-the-system-libjpeg-instead-of-the-bund.patch
# Let NO_LOCAL_RPATH=1 drop the insecure "./" runpath from the executables.
Patch5:         0006-BuildSystem-let-distributions-build-executables-with.patch
# NiViewer goes full screen but kept drawing in a 1280x1024 corner, with its
# pointer away from the mouse.
Patch6:         0007-NiViewer-scale-the-picture-to-the-window-on-reshape.patch
# The Astra Pro's colour camera is a separate UVC device: offer it, read via
# V4L2, as the device's colour sensor.
Patch7:         0008-PS1080-colour-stream-from-the-Orbbec-Astra-Pro-s-UVC.patch
# NiViewer laid out a fixed 5:4 space with pictures pinned to the top-left.
Patch8:         0009-NiViewer-use-the-whole-screen-and-centre-the-picture.patch
# Use the UVC camera even if the firmware claims an image sensor of its own.
Patch9:         0010-PS1080-prefer-the-Astra-Pro-s-UVC-camera-to-a-firmwa.patch

# The upstream x86 build system passes -msse3; Arm needs PLATFORM=Arm and has
# not been tested.
ExclusiveArch:  x86_64

BuildRequires:  gcc-c++
BuildRequires:  make
BuildRequires:  libusb1-devel
BuildRequires:  libjpeg-turbo-devel
BuildRequires:  kernel-headers
BuildRequires:  systemd-devel
BuildRequires:  systemd-rpm-macros
BuildRequires:  freeglut-devel
BuildRequires:  mesa-libGL-devel
BuildRequires:  python3

%description
OpenNI2 is the low-level runtime and driver framework for structured-light
depth cameras: PrimeSense Carmine, ASUS Xtion and, with the driver patch in
this package, the Orbbec Astra Pro depth sensor (2bc5:0403).

It provides libOpenNI2, the PS1080, PSLink and recording (OniFile) drivers,
a system-wide configuration in /etc/openni2 and udev rules that grant the
logged-in user access to the sensors.

Drivers are loaded from %{_libdir}/openni2/Drivers, the same directory used by
Fedora's libfreenect-openni (Kinect v1) driver.

The Astra Pro colour camera (2bc5:0501) is a standard UVC webcam and is read
through V4L2 (/dev/video*), not through OpenNI2.


%package devel
Summary:        Development files for OpenNI2
Requires:       %{name}%{?_isa} = %{version}-%{release}

%description devel
C and C++ headers, pkg-config file (libopenni2) and the linker symlink for
building applications against OpenNI2.  The Python "openni" binding loads
libOpenNI2.so and therefore needs this package too.


%package tools
Summary:        OpenNI2 viewer and sensor consoles
# NiViewer2 compiles in the header-only glh helpers (BSD-3-Clause).
License:        Apache-2.0 AND BSD-3-Clause
Requires:       %{name}%{?_isa} = %{version}-%{release}
Provides:       bundled(glh)

%description tools
NiViewer2, an OpenGL viewer for the depth, IR and colour streams, plus the
PS1080Console and PSLinkConsole sensor maintenance consoles.


%prep
%autosetup -p1 -n OpenNI2-%{commit}
# Use Fedora's libraries instead of the copies shipped in ThirdParty/:
#  - libjpeg 6b -> libjpeg-turbo (patch 0005)
#  - OpenGL/GLUT headers and Windows GLUT binaries -> mesa-libGL and freeglut
# Only glh (header-only helpers for NiViewer, not packaged in Fedora) stays.
rm -rf ThirdParty/LibJPEG
rm -rf ThirdParty/GL/GL ThirdParty/GL/glut32.* ThirdParty/GL/glut64.*


%build
# The PSCommon build system appends its own flags to CFLAGS and LDFLAGS taken
# from the environment.  ALLOW_WARNINGS keeps this 2013-era code from failing
# on warnings introduced by newer compilers.
export CFLAGS="%{build_cxxflags} -DONI_SYSTEM_CONFIGURATION_FILE=\\\"%{_sysconfdir}/openni2/OpenNI.ini\\\""
export LDFLAGS="%{build_ldflags}"

# Java wrappers and samples are not packaged.
%make_build ALLOW_WARNINGS=1 NO_LOCAL_RPATH=1 \
    Source/Core \
    Source/Drivers/PS1080 \
    Source/Drivers/PS1080/PS1080Console \
    Source/Drivers/PSLink \
    Source/Drivers/PSLink/PSLinkConsole \
    Source/Drivers/OniFile \
    Source/Tools/NiViewer


%install
BIN=Bin/x64-Release

install -D -p -m 0755 ${BIN}/libOpenNI2.so \
    %{buildroot}%{_libdir}/libOpenNI2.so.%{soversion}
ln -s libOpenNI2.so.%{soversion} %{buildroot}%{_libdir}/libOpenNI2.so

for drv in libPS1080.so libPSLink.so libOniFile.so; do
    install -D -p -m 0755 ${BIN}/OpenNI2/Drivers/${drv} \
        %{buildroot}%{_libdir}/openni2/Drivers/${drv}
done

# Configuration lives in /etc; the drivers read their ini from their own
# directory, so point that at /etc with symlinks.
install -d %{buildroot}%{_sysconfdir}/openni2
sed -e 's|^;Repository=.*|Repository=%{_libdir}/openni2/Drivers|' \
    Config/OpenNI.ini > %{buildroot}%{_sysconfdir}/openni2/OpenNI.ini
for ini in PS1080.ini PSLink.ini; do
    install -p -m 0644 Config/OpenNI2/Drivers/${ini} %{buildroot}%{_sysconfdir}/openni2/${ini}
    ln -rs %{buildroot}%{_sysconfdir}/openni2/${ini} %{buildroot}%{_libdir}/openni2/Drivers/${ini}
done

install -D -p -m 0755 ${BIN}/NiViewer        %{buildroot}%{_bindir}/NiViewer2
install -D -p -m 0755 ${BIN}/PS1080Console   %{buildroot}%{_bindir}/PS1080Console
install -D -p -m 0755 ${BIN}/PSLinkConsole   %{buildroot}%{_bindir}/PSLinkConsole

install -d %{buildroot}%{_includedir}/openni2
cp -pr Include/* %{buildroot}%{_includedir}/openni2/

install -d %{buildroot}%{_libdir}/pkgconfig
cat > %{buildroot}%{_libdir}/pkgconfig/libopenni2.pc <<EOF
prefix=%{_prefix}
libdir=%{_libdir}
includedir=%{_includedir}/openni2

Name: OpenNI2
Description: Open Natural Interaction 2 runtime for depth sensors
Version: %{version}
Cflags: -I\${includedir}
Libs: -L\${libdir} -lOpenNI2
EOF

install -D -p -m 0644 %{SOURCE1} %{buildroot}%{_udevrulesdir}/60-openni2.rules


%check
LIB=%{buildroot}%{_libdir}/libOpenNI2.so.%{soversion}

readelf -d ${LIB} | grep -q 'SONAME.*libOpenNI2.so.%{soversion}'

# No runpath in the installed programs (check-rpaths rejects "./").
for exe in NiViewer2 PS1080Console PSLinkConsole; do
    if readelf -d %{buildroot}%{_bindir}/${exe} | grep -qE 'RPATH|RUNPATH'; then
        echo "${exe} still has a runpath" >&2
        exit 1
    fi
done

# JPEG comes from the system library, not from a bundled copy.
for so in ${LIB} %{buildroot}%{_libdir}/openni2/Drivers/libPS1080.so %{buildroot}%{_libdir}/openni2/Drivers/libOniFile.so; do
    readelf -d ${so} | grep -q 'NEEDED.*libjpeg'
    if nm -D --defined-only ${so} | grep -q ' jpeg_'; then
        echo "bundled libjpeg symbols in ${so}" >&2
        exit 1
    fi
done

# The system configuration must point at the packaged drivers.
grep -qx 'Repository=%{_libdir}/openni2/Drivers' %{buildroot}%{_sysconfdir}/openni2/OpenNI.ini

# The Astra Pro id must be in the PS1080 supported-product table.
python3 - %{buildroot}%{_libdir}/openni2/Drivers/libPS1080.so <<'PY'
import sys
data = open(sys.argv[1], "rb").read()
assert bytes.fromhex("c52b0304") in data, "2bc5:0403 missing from libPS1080.so"
assert b"SpeckleFilter" in data, "speckle filter property missing from libPS1080.so"
assert b"OPENNI2_UVC_COLOR" in data, "UVC colour stream missing from libPS1080.so"
PY

# Initialise OpenNI2 from an ini that points at the packaged drivers: proves
# the library loads its drivers from an absolute repository.
TMP=$(mktemp -d)
cp -p ${LIB} ${TMP}/libOpenNI2.so
printf '[Drivers]\nRepository=%s\n' %{buildroot}%{_libdir}/openni2/Drivers > ${TMP}/OpenNI.ini
python3 - ${TMP}/libOpenNI2.so <<'PY'
import ctypes, sys
lib = ctypes.CDLL(sys.argv[1])
lib.oniGetExtendedError.restype = ctypes.c_char_p
rc = lib.oniInitialize(2002)
assert rc == 0, lib.oniGetExtendedError().decode(errors="replace")
lib.oniShutdown()
PY
rm -rf ${TMP}


%files
%license LICENSE NOTICE
%doc README.md CHANGES.txt
%{_libdir}/libOpenNI2.so.%{soversion}
%dir %{_libdir}/openni2
%dir %{_libdir}/openni2/Drivers
%{_libdir}/openni2/Drivers/libPS1080.so
%{_libdir}/openni2/Drivers/libPSLink.so
%{_libdir}/openni2/Drivers/libOniFile.so
%{_libdir}/openni2/Drivers/PS1080.ini
%{_libdir}/openni2/Drivers/PSLink.ini
%dir %{_sysconfdir}/openni2
%config(noreplace) %{_sysconfdir}/openni2/OpenNI.ini
%config(noreplace) %{_sysconfdir}/openni2/PS1080.ini
%config(noreplace) %{_sysconfdir}/openni2/PSLink.ini
%{_udevrulesdir}/60-openni2.rules


%files devel
%{_includedir}/openni2/
%{_libdir}/libOpenNI2.so
%{_libdir}/pkgconfig/libopenni2.pc


%files tools
%{_bindir}/NiViewer2
%{_bindir}/PS1080Console
%{_bindir}/PSLinkConsole


%changelog
* Fri Dec 04 2026 Moacyr Prado <mwprado@github> - 2.2.0.33-5.git3b787cc
- PS1080 prefers the Astra Pro's UVC camera to an image sensor the firmware
  reports but that sends no pictures

* Fri Dec 04 2026 Moacyr Prado <mwprado@github> - 2.2.0.33-4.git3b787cc
- NiViewer2 uses the whole width of wide screens and centres its pictures,
  also side by side

* Fri Dec 04 2026 Moacyr Prado <mwprado@github> - 2.2.0.33-3.git3b787cc
- PS1080 offers the Astra Pro's UVC camera as its colour sensor (V4L2,
  YUYV/MJPEG to RGB888), so NiViewer2 and other OpenNI2 programs show colour

* Fri Dec 04 2026 Moacyr Prado <mwprado@github> - 2.2.0.33-2.git3b787cc
- NiViewer2 scales the picture to the window, centred, instead of a 1280x1024
  corner, and its pointer follows the mouse again

* Thu Dec 03 2026 Moacyr Prado <mwprado@github> - 2.2.0.33-1.git3b787cc
- Initial package of the Structure OpenNI2 tree
- PS1080 driver recognises the Orbbec Astra Pro depth sensor (2bc5:0403)
- System-wide /etc/openni2 configuration, drivers in %%{_libdir}/openni2/Drivers
- Versioned soname libOpenNI2.so.0; udev rules use uaccess
- Depth speckle filter in the PS1080 driver, automatic for Orbbec sensors
- Use Fedora's libjpeg-turbo, Mesa GL and freeglut instead of the bundled copies
- Build the tools without the insecure ./ runpath
