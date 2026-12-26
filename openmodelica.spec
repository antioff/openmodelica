# openmodelica.spec - OpenModelica, modeling and simulation environment for
# the Modelica language, for ALT Linux p11 (AltLinux).
#
# NOTE (ASCII header): rpmbuild in ALT checks the beginning of a spec file
# and refuses it ("does not appear to be a specfile") when it contains
# non-ASCII bytes. This English header is therefore kept longer than 1 KiB
# and all detailed comments in Russian follow below it. Do not shorten it
# and do not put Russian text above the line of dashes.
#
# Packages made from this spec:
#   openmodelica            graphical programs: OMEdit, OMNotebook, OMShell, OMPlot
#   openmodelica-omc        compiler omc, simulation runtimes, OMSimulator
#   openmodelica-libraries  Modelica Standard Library for work without Internet
#
# Upstream: https://github.com/OpenModelica/OpenModelica (AGPL-3.0 or OSMC-PL).
# files/*.tar.xz are made by prepare-sources.sh from the official source
# archive (about 1 GB) and hold only what the build reads. Rust crates and
# the Modelica Standard Library are in the second archive, because there is
# no network in hasher.
#
# Everything is installed into its own prefix, libdir/openmodelica: omc finds
# its files relative to the library and expects "lib", "include" and "share"
# side by side. The programs are linked into /usr/bin.
#
# Build: ~/aflinux/git/RPM/build-gear.sh openmodelica (hasher p11).
# Update: ./update-sources.sh [-c], see README.md.
# -------------------------------------------------------------------------
# Пакет openmodelica: среда моделирования на языке Modelica. В p11 и Sisyphus его
# нет, в старых ветках ALT была 1.17 на Qt 5 и autotools; эта сборка на cmake и Qt 6.
# Какие библиотеки системные, а какие встроены и почему: README.md и ../SYSTEM-LIBS.md.

%define _unpackaged_files_terminate_build 1
# промежуточный код компилятора на Си огромный, LTO на нём не проверялась
%global optflags_lto %nil
%global omdir %_libdir/openmodelica
# каталог библиотек, имя задаёт cmake OpenModelica
%global omlib %omdir/lib/x86_64-linux-gnu/omc

# библиотеки в своём каталоге, наружу их не объявлять
%add_findprov_skiplist %omdir/*
# ссылки: $ORIGIN от /usr/bin указывает не туда, зависимости берутся с самих программ
%add_findreq_skiplist %_bindir/*
# модули Python лежат вне sitelib, их зависимости записаны ниже руками
%add_findreq_skiplist %omlib/OMSimulator/*
%add_findreq_skiplist %omlib/OMSimulatorGui/*
%add_findreq_skiplist %omdir/share/*
%add_findreq_skiplist %omdir/include/*
%add_findreq_skiplist %_datadir/openmodelica/*
%add_verify_elf_skiplist %omdir/share/*

Name: openmodelica
Version: 1.28.0
Release: alt2
Summary: Modeling and simulation environment based on the Modelica language
License: AGPL-3.0-only OR OSMC-PL-1.8
Group: Sciences/Mathematics
Url: https://openmodelica.org/
Vcs: https://github.com/OpenModelica/OpenModelica
Packager: antioff <nobody@altlinux.org>

ExclusiveArch: x86_64

Source0: %name-%version.tar.xz
Source1: %name-vendor-%version.tar.xz
Source2: openmodelica-omedit.desktop
Source3: openmodelica-omnotebook.desktop
Source4: openmodelica-omshell.desktop
Source5: WaterHammer.mo
Source6: WaterHammer.mos

# системный ZeroMQ ищется через pkg-config: файлов CMake в p11 нет.
# CMinpack только встроенный: в нём у hybrj_ есть лишний аргумент userData, с
# системным расчёт моделей с нелинейными уравнениями падает (../SYSTEM-LIBS.md)
Patch1: openmodelica-alt-pkgconfig.patch

BuildRequires(pre): rpm-macros-cmake
BuildRequires: /proc
BuildRequires: cmake gcc-c++ gcc-fortran flex libgomp-devel
BuildRequires: rust rust-cargo
BuildRequires: java-21-openjdk-headless
BuildRequires: gettext-tools
BuildRequires: libcurl-devel libexpat-devel libffi-devel libuuid-devel zlib-devel
BuildRequires: libminizip-devel libzeromq-devel
BuildRequires: libhdf5-devel liblapack-devel libblas-devel
BuildRequires: ocl-icd-devel opencl-headers
BuildRequires: libreadline-devel libncurses-devel
BuildRequires: boost-devel boost-filesystem-devel boost-program_options-devel
BuildRequires: libGL-devel libGLU-devel
BuildRequires: qt6-base-devel qt6-svg-devel qt6-5compat-devel qt6-tools-devel
BuildRequires: qt6-declarative-devel qt6-quick3d-devel qt6-httpserver-devel
BuildRequires: qt6-webengine-devel libqwt6-qt6-devel
BuildRequires: ImageMagick-tools librsvg-utils patchelf

Requires: %name-omc = %EVR
Requires: %name-libraries = %EVR
# окно OMSimulatorGui и расчёт SSP из OMEdit написаны на Python
Requires: python3-module-pyside6 python3-module-pyqtgraph python3-module-zmq

%description
OpenModelica is a modeling and simulation environment based on the Modelica
language: hydraulics, heat transfer, mechanics, electrical circuits and
control in one model. This package has the graphical programs: the model
editor OMEdit, OMNotebook, OMShell, OMPlot and OMSimulatorGui.

%package omc
Summary: OpenModelica compiler and simulation runtime
Group: Sciences/Mathematics
# omc переводит модель в Си и собирает её этими программами
Requires: gcc gcc-c++ make cmake zip unzip
Requires: liblapack-devel libblas-devel libexpat-devel libgomp-devel
# OMSimulator
Requires: python3 python3-module-lxml python3-module-numpy python3-module-scipy

%description omc
The OpenModelica compiler omc, the simulation runtimes in C and C++, export
and import of FMU, OMSimulator and the text shell OMShell-terminal. Enough
to run simulations from scripts without a graphical session.

%package libraries
Summary: Modelica Standard Library for OpenModelica
License: BSD-3-Clause
Group: Sciences/Mathematics
BuildArch: noarch

%description libraries
Versions 3.2.3, 4.0.0 and 4.1.0 of the Modelica Standard Library as a package
cache of OpenModelica: they are installed into the home directory of the
user on the first start, no Internet connection is needed.

%prep
%setup -a1
%patch1 -p1
# MUMPS для Ipopt: без этого каталога cmake качает его из сети
mv %name-vendor-%version/mumps \
	OMCompiler/3rdParty/moo/third-party/Ipopt.cmake/ThirdParty/MUMPS/sources
# cargo: крейты только из архива, без сети
cat > cargo-vendor.toml <<'EOF'
[source.crates-io]
replace-with = "vendored-sources"

[source.vendored-sources]
directory = "%name-vendor-%version/cargo-vendor"
EOF

%build
export CARGO_PROFILE_RELEASE_DEBUG=1
%cmake -Wno-dev \
	-DCMAKE_BUILD_TYPE=Release \
	-DCMAKE_INSTALL_PREFIX=%omdir \
	-DCMAKE_SKIP_INSTALL_RPATH:BOOL=OFF \
	-DOM_USE_CCACHE=OFF \
	-DOM_ENABLE_TESTSUITE=OFF \
	-DOM_UPDATE_TRANSLATIONS=OFF \
	-DOM_OMEDIT_BUNDLE_LANGUAGE_SERVER=OFF \
	-DOM_USE_SYSTEM_ZLIB=ON \
	-DOM_USE_SYSTEM_EXPAT=ON \
	-DOM_USE_SYSTEM_MINIZIP=ON \
	-DOM_USE_SYSTEM_LIBFFI=ON \
	-DOM_USE_SYSTEM_ZMQ=ON \
	-DOM_USE_SYSTEM_CMINPACK=OFF \
	-DOM_USE_SYSTEM_QWT=ON \
	-DQT_DEFAULT_MAJOR_VERSION=6
%cmake_build

%install
%cmake_install
# MUMPS ставит свои заголовки в каталог сборки, они не нужны
rm -rf %buildroot%_usrsrc/RPM

# стандартная библиотека Modelica: omc распаковывает её пользователю отсюда
mkdir -p %buildroot%omdir/share/omlibrary/cache
install -pm644 libraries/install-index.json \
	%buildroot%omdir/share/omlibrary/cache/index.json
install -pm644 %name-vendor-%version/omlibrary/*.zip \
	%buildroot%omdir/share/omlibrary/cache/

# статические библиотеки, которые уже вошли в libSimulationRuntimeC.so, libmoo.so
# и omc; сборка моделей и FMU их не подключает (около 270 МБ).
# liblis.a остаётся: её ищет сборка FMU
pushd %buildroot%omlib
rm -f lib{OMSimulator,ipopt,primme,ColPack,dmumps,mumps_common,seq,pord,metis,simdjson,fmt}.a
rm -rf cmake/{ColPack,simdjson,fmt} pkgconfig/{simdjson,fmt}.pc
# cargo не пишет RPATH, а соседние библиотеки искать нужно здесь же
patchelf --set-rpath '$ORIGIN' libSimulationRuntimeRust.so
popd

# программы в PATH; домашний каталог omc находит по месту своей библиотеки
mkdir -p %buildroot%_bindir
for f in omc OMSimulator OMShell-terminal \
		OMEdit OMNotebook OMShell OMPlot OMSimulatorGui; do
	test -x %buildroot%omdir/bin/$f
	ln -sr %buildroot%omdir/bin/$f %buildroot%_bindir/$f
done

# команды по имени пакета: окно (редактор моделей) и терминал (компилятор)
ln -s OMEdit %buildroot%_bindir/openmodelica
ln -s omc %buildroot%_bindir/openmodelica-cli

mkdir -p %buildroot%_man1dir
install -pm644 doc/manpages/*.1 %buildroot%_man1dir/
rm -rf %buildroot%omdir/share/man

for f in %SOURCE2 %SOURCE3 %SOURCE4; do
	install -Dpm644 $f %buildroot%_desktopdir/${f##*/}
done
mkdir -p %buildroot%_iconsdir/hicolor/{scalable,256x256,48x48}/apps
install -pm644 OMNotebook/OMNotebook/OMNotebookGUI/Resources/OMNotebook_icon.svg \
	%buildroot%_iconsdir/hicolor/scalable/apps/omnotebook.svg
install -pm644 OMShell/OMShell/OMShellGUI/Resources/omshell-large.svg \
	%buildroot%_iconsdir/hicolor/scalable/apps/omshell.svg
for s in 48 256; do
	magick OMEdit/OMEditLIB/Resources/icons/omedit.png -resize ${s}x$s \
		%buildroot%_iconsdir/hicolor/${s}x$s/apps/omedit.png
done

mkdir -p %buildroot%_datadir/%name/examples
install -pm644 %SOURCE5 %SOURCE6 %buildroot%_datadir/%name/examples/

%check
# настоящий расчёт: распаковка библиотеки без сети, гидроудар, модель MSL.
# Скачок давления сверяется с формулой Жуковского rho*a*v0 = 12 бар.
export HOME=$PWD/check-home
rm -rf $HOME; mkdir -p $HOME/run; cd $HOME/run
cp %SOURCE5 %SOURCE6 .
%buildroot%omdir/bin/omc WaterHammer.mos | tee hammer.log
cat > test.mos <<'EOF'
loadFile("WaterHammer.mo"); getErrorString();
val(pValve, 1.2, "WaterHammer_res.mat") - val(pValve, 0.9, "WaterHammer_res.mat");
if abs((val(pValve, 1.2, "WaterHammer_res.mat") - val(pValve, 0.9, "WaterHammer_res.mat"))/12e5 - 1) > 0.05 then
  print("HAMMER WRONG\n"); exit(1);
end if;
installPackage(Modelica, "4.1.0"); getErrorString();
loadModel(Modelica, {"4.1.0"}); getErrorString();
r := simulate(Modelica.Fluid.Examples.HeatingSystem, stopTime=100); getErrorString();
if r.resultFile == "" then print("MSL WRONG\n"); exit(1); end if;
print("CHECK OK\n");
EOF
%buildroot%omdir/bin/omc test.mos | tee test.log
grep -q "CHECK OK" test.log
# выгрузка FMU (нужны статические библиотеки) и расчётная библиотека на C++
cat > fmu.mos <<'EOF'
loadFile("WaterHammer.mo"); getErrorString();
buildModelFMU(WaterHammer, version="2.0", fmuType="me_cs"); getErrorString();
loadModel(Modelica); getErrorString();
setCommandLineOptions("--simCodeTarget=Cpp"); getErrorString();
r := simulate(Modelica.Blocks.Examples.PID_Controller, stopTime=1); getErrorString();
if r.resultFile <> "" then print("CPP OK\n"); end if;
EOF
%buildroot%omdir/bin/omc fmu.mos | tee fmu.log
test -s WaterHammer.fmu
grep -q "CPP OK" fmu.log

%files
%_bindir/openmodelica
%_bindir/OMEdit
%_bindir/OMNotebook
%_bindir/OMPlot
%_bindir/OMShell
%_bindir/OMSimulatorGui
%_desktopdir/*.desktop
%_iconsdir/hicolor/*/apps/*
%_man1dir/OMEdit.1*
%_man1dir/OMNotebook.1*
%_man1dir/OMPlot.1*
%_man1dir/OMShell.1*
%omdir/bin/OMEdit
%omdir/bin/OMNotebook
%omdir/bin/OMPlot
%omdir/bin/OMShell
%omdir/bin/OMSimulatorGui
%omlib/OMSimulatorGui
%omlib/libOMPlotLib.so
%omlib/libomsensplugin.so
%omdir/share/OMSimulator
%omdir/share/omedit
%omdir/share/omnotebook
%omdir/share/omplot
%omdir/share/omshell

%files omc
%doc OSMC-License.txt OSMC-Runtime-License.txt README.md
%_bindir/openmodelica-cli
%_bindir/omc
%_bindir/OMSimulator
%_bindir/OMShell-terminal
%_man1dir/omc.1*
%_man1dir/omc-diff.1*
%_man1dir/OMShell-terminal.1*
%_man1dir/OMSimulator.1*
%_datadir/%name
%omdir
%exclude %omdir/bin/OMEdit
%exclude %omdir/bin/OMNotebook
%exclude %omdir/bin/OMPlot
%exclude %omdir/bin/OMShell
%exclude %omdir/bin/OMSimulatorGui
%exclude %omlib/OMSimulatorGui
%exclude %omlib/libOMPlotLib.so
%exclude %omlib/libomsensplugin.so
%exclude %omdir/share/OMSimulator
%exclude %omdir/share/omedit
%exclude %omdir/share/omnotebook
%exclude %omdir/share/omplot
%exclude %omdir/share/omshell
%exclude %omdir/share/omlibrary

%files libraries
%dir %omdir
%dir %omdir/share
%omdir/share/omlibrary

%changelog
* Sun Dec 27 2026 antioff <nobody@altlinux.org> 1.28.0-alt2
- Added the commands openmodelica (OMEdit) and openmodelica-cli (omc).

* Fri Dec 25 2026 antioff <nobody@altlinux.org> 1.28.0-alt1
- Initial build for p11 (AltLinux).
