#!/bin/sh -eu
# Из официального архива OpenModelica сделать два архива для пакета.
#
# Запуск: prepare-sources.sh ZIP ВЕРСИЯ КАТАЛОГ [КЭШ]
#   ZIP      OpenModelica-v<версия>-src-with-submodules.zip (около 1 ГБ)
#   КАТАЛОГ  куда положить результат (обычно files/)
#   КЭШ      скачанные крейты Rust и библиотеки Modelica (можно хранить)
# Результат:
#   openmodelica-<версия>.tar.xz         исходники без того, что при сборке не
#                                        нужно (тесты, документация библиотек,
#                                        неиспользуемые части SuiteSparse)
#   openmodelica-vendor-<версия>.tar.xz  крейты Rust (cargo-vendor/) и архивы
#                                        стандартной библиотеки Modelica (omlibrary/),
#                                        решатель MUMPS (mumps/): cmake скачал бы его сам
# Файлы одинаковые при каждом запуске (порядок, даты, владельцы заданы).
[ $# -ge 3 ] || { echo "usage: $0 ZIP VERSION OUTDIR [CACHE]" >&2; exit 2; }
ZIP="$(readlink -f "$1")"; V="$2"; OUT="$(readlink -f "$3")"
G="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
W="$(mktemp -d "${TMPDIR:-/tmp}/om-src.XXXXXX")"
trap 'rm -rf "$W"' EXIT
CACHE="${4:-$W/cache}"
mkdir -p "$CACHE/crates" "$CACHE/omlibrary"

unzip -q "$ZIP" -d "$W/x"
S="$W/openmodelica-$V"
mv "$W/x/OpenModelica-v$V" "$S"

# что при сборке не читается
P3="$S/OMCompiler/3rdParty"
rm -rf "$S/testsuite" "$S/OMSimulator/testsuite" \
	"$S/OMSimulator/3rdParty/sundials" "$S/OMSimulator/3rdParty/SuiteSparse" \
	"$S"/doc/*.doc "$S/doc/UsersGuide" "$S/doc/SimulationRuntime" \
	"$P3/sundials/doc" "$P3/sundials/test" "$P3/sundials/examples" \
	"$P3/sundials/benchmarks" "$P3/sundials/bindings"
# SuiteSparse: OpenModelica собирает только эти части (см. SUITESPARSE_ENABLE_PROJECTS)
for d in "$P3"/SuiteSparse/*/; do
	case "$(basename "$d")" in
		SuiteSparse_config|AMD|COLAMD|BTF|KLU) ;;
		*) rm -rf "$d" ;;
	esac
done
# готовые программы Windows в исходниках не нужны
find "$S" -type f \( -iname '*.exe' -o -iname '*.dll' \) -delete

# крейты Rust по трём Cargo.lock, которые собирает cmake
python3 -I "$G/vendor-crates.py" "$W/vendor/cargo-vendor" "$CACHE/crates" \
	"$S/OMCompiler/SimulationRuntime/rust/Cargo.lock" \
	"$S/OMCompiler/SimulationRuntime/rust/openmodelica_simulation_runtime_fmu/Cargo.lock" \
	"$S/OMCompiler/Compiler/runtime/rust/Cargo.lock"

# стандартная библиотека Modelica: то, что делает цель omlibrary, без omc
mkdir -p "$W/vendor/omlibrary"
for u in $(sed -n 's/.*"zipfile": *"\([^"]*\)".*/\1/p' "$S/libraries/install-index.json" | sort -u); do
	f="$CACHE/omlibrary/$(basename "$u")"
	[ -s "$f" ] || { curl -fsSL -o "$f.part" "$u"; mv "$f.part" "$f"; }
	unzip -tqq "$f"
	cp "$f" "$W/vendor/omlibrary/"
done

# MUMPS: версия записана в сборке Ipopt. Разработчики OpenModelica контрольную
# сумму не проверяют, здесь она сверена с той, что записана в Spack.
MV="$(sed -n 's/.*set(MUMPS_VERSION "\([0-9.]*\)").*/\1/p' "$P3/moo/third-party/Ipopt.cmake/ThirdParty/CMakeLists.txt")"
case "$MV" in
	5.8.1) MS=e91b6dcd93597a34c0d433b862cf303835e1ea05f12af073b06c32f652f3edd8 ;;
	*) echo "MUMPS '$MV': add its sha256 to $0" >&2; exit 1 ;;
esac
f="$CACHE/MUMPS_$MV.tar.gz"
[ -s "$f" ] || { curl -fsSL -o "$f.part" "https://mumps-solver.org/MUMPS_$MV.tar.gz"; mv "$f.part" "$f"; }
echo "$MS  $f" | sha256sum -c -
mkdir "$W/vendor/mumps"
tar -xzf "$f" -C "$W/vendor/mumps" --strip-components=1

mv "$W/vendor" "$W/openmodelica-vendor-$V"
for n in "openmodelica-$V" "openmodelica-vendor-$V"; do
	tar -C "$W" --sort=name --owner=0 --group=0 --numeric-owner \
		--mtime='2026-01-01 00:00:00Z' -cf - "$n" | xz -6 -T0 > "$OUT/$n.tar.xz"
done
ls -l "$OUT"/*"$V".tar.xz
