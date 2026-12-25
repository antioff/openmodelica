#!/bin/sh -eu
# Обновить openmodelica до нового стабильного релиза OpenModelica.
#
# Что делает:
#  1) спрашивает у GitHub API последний стабильный релиз
#     OpenModelica/OpenModelica (версии -dev туда не попадают);
#     -t ВЕРСИЯ: взять этот релиз;
#  2) если он не новее Version в spec, ничего не меняет;
#  3) скачивает OpenModelica-v<версия>-src-with-submodules.zip (около 1 ГБ),
#     сверяет sha256 с полем digest GitHub;
#  4) prepare-sources.sh делает из него два архива в files/ (исходники без
#     лишнего; крейты Rust, библиотека Modelica и MUMPS);
#  5) накладывает патчи из spec на новые исходники: если какой-то не
#     накладывается, останавливается, spec не меняет;
#  6) Version, Release alt1, changelog; прежние архивы удаляются;
#  7) с -c: коммит, gear-create-tag, сборка и выкладка (../build-gear.sh).
#
# Запуск: ./update-sources.sh [-t ВЕРСИЯ] [-c]
# Нужно около 8 ГБ места в каталоге TMPDIR (по умолчанию ~/build-tmp или /tmp).
# Сборка без -c: HSH_NUMBER=1 ../build-gear.sh openmodelica
COMMIT=0
TARGET=""
while getopts ct: o; do
	case "$o" in
		c) COMMIT=1 ;;
		t) TARGET="${OPTARG#v}" ;;
		*) echo "usage: $0 [-t VERSION] [-c]" >&2; exit 2 ;;
	esac
done
G="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
SPEC="$G/openmodelica.spec"
API=https://api.github.com/repos/OpenModelica/OpenModelica
cd "$G"
[ -z "$(git status --porcelain)" ] || { echo "uncommitted changes in $G, commit them first" >&2; exit 1; }
[ -n "${TMPDIR:-}" ] || { [ -d /srv/a_zamilov/build-tmp ] && export TMPDIR=/srv/a_zamilov/build-tmp; } || :
T="$(mktemp -d)"
trap 'rm -rf "$T"' EXIT

# 1) релиз
if [ -n "$TARGET" ]; then
	curl -fsSL "$API/releases/tags/v$TARGET" > "$T/rel.json"
else
	curl -fsSL "$API/releases/latest" > "$T/rel.json"
fi
NEW="$(python3 -I -c 'import json,sys; print(json.load(open(sys.argv[1]))["tag_name"].lstrip("v"))' "$T/rel.json")"
echo "$NEW" | grep -qE '^[0-9]+(\.[0-9]+)+$' || { echo "bad release tag '$NEW'" >&2; exit 1; }
OLD="$(sed -n 's/^Version:[[:space:]]*//p' "$SPEC" | head -1)"

# 2) сравнение
echo "spec $OLD, upstream $NEW"
[ "$(rpmvercmp "$NEW" "$OLD")" -gt 0 ] || { echo "already up to date"; exit 0; }

# 3) архив и его sha256
Z="OpenModelica-v$NEW-src-with-submodules.zip"
DIGEST="$(python3 -I -c '
import json, sys
for a in json.load(open(sys.argv[1]))["assets"]:
    if a["name"] == sys.argv[2]:
        print((a.get("digest") or "").replace("sha256:", ""))
' "$T/rel.json" "$Z")"
[ -n "$DIGEST" ] || { echo "no $Z with sha256 digest in the release" >&2; exit 1; }
curl -fL --progress-bar -o "$T/$Z" \
	"https://github.com/OpenModelica/OpenModelica/releases/download/v$NEW/$Z"
echo "$DIGEST  $T/$Z" | sha256sum -c -

# 4) архивы пакета
mkdir "$T/out" "$T/src"
TMPDIR="$T" ./prepare-sources.sh "$T/$Z" "$NEW" "$T/out"
rm -f "$T/$Z"

# 5) патчи
tar xJf "$T/out/openmodelica-$NEW.tar.xz" -C "$T/src" --strip-components=1
for p in $(sed -n 's/^Patch[0-9]*:[[:space:]]*//p' "$SPEC"); do
	if (cd "$T/src" && patch -p1 -s < "$G/$p" >/dev/null); then
		echo "patch ok: $p"
	else
		echo "PATCH FAILS: $p; spec NOT changed, update the patch (README.md)" >&2
		exit 1
	fi
done

# 6) архивы и spec
git rm -q --cached "files/openmodelica-$OLD.tar.xz" "files/openmodelica-vendor-$OLD.tar.xz"
rm -f "files/openmodelica-$OLD.tar.xz" "files/openmodelica-vendor-$OLD.tar.xz"
mv "$T"/out/*.tar.xz files/
git add files
sed -i "0,/^Version:.*/s//Version: $NEW/; 0,/^Release:.*/s//Release: alt1/" "$SPEC"
add_changelog -e "- New version $NEW." "$SPEC"
echo "updated: $OLD -> $NEW"

# 7) коммит, тег, сборка
if [ "$COMMIT" = 1 ]; then
	git add "$SPEC"
	git commit -q -m "$NEW-alt1"
	gear-create-tag
	"$G/../build-gear.sh" openmodelica
fi
