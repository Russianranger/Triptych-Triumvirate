#!/usr/bin/env bash
# Run from a checkout with the Linux build dependencies installed.
set -euo pipefail
cd "$(dirname "$0")/.."
build_dir="${BUILD_DIR:-build-check}"
base=()
if [[ $# -gt 0 ]]; then
    base=(--since "$1")
fi
python3 Release-NMS-Server/utils/scripts/generate_fork_data_fixes.py --check
python3 -m unittest discover -s Release-NMS-Server/utils/scripts/tests
python3 tools/check_fork_fixes.py --syntax "${base[@]}" --fixtures
cmake -S Release-NMS-Server -B "$build_dir" -G Ninja \
    -DEQEMU_BUILD_TESTS=ON -DEQEMU_BUILD_PERL=ON -DEQEMU_BUILD_LUA=ON \
    -DEQEMU_BUILD_LOGIN=ON -DCMAKE_BUILD_TYPE=RelWithDebInfo \
    -DCMAKE_CXX_FLAGS_RELWITHDEBINFO="-O0 -g0 -DNDEBUG"
cmake --build "$build_dir" --parallel "${BUILD_JOBS:-2}" \
    --target tests shared_memory world zone loginserver eqlaunch ucs queryserv
ctest --test-dir "$build_dir" -R '^server_unit_tests$' --no-tests=error --output-on-failure
