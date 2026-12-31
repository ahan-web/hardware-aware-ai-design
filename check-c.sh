#!/bin/sh
set -eu
CDPATH= cd "$(dirname "$0")"
build=$(mktemp -d "${TMPDIR:-/tmp}/hwai.XXXXXXXX")
trap 'rm -rf -- "$build"' EXIT
trap 'exit 1' HUP INT TERM

compile() {
    cc -std=c11 -Wall -Wextra -Werror -pedantic -O2 -I"$lab/src" "$@" -lm
}

for number in 01 02 03 04 05 06 07 08 09 10 11 12; do
    set -- "$number"-*/
    if [ "$#" -ne 1 ] || [ ! -d "$1" ]; then
        echo "Expected one exercise directory for $number" >&2
        exit 1
    fi
    lab=${1%/}
    echo "== $lab =="
    compile "$lab"/src/*.c -o "$build/demo"
    "$build/demo"
    rc=0
    "$build/demo" --fault || rc=$?
    if [ "$rc" -ne 1 ]; then
        echo "$lab --fault returned $rc, expected 1" >&2
        exit 1
    fi
    compile -DLAB_NO_MAIN "$lab"/src/*.c "$lab"/tests/*.c -o "$build/test"
    "$build/test"
done
echo "All 12 C11 exercises passed."
