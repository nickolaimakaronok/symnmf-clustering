#!/bin/bash
# Run valgrind over every symnmf code path
set -u
VG="valgrind --leak-check=full --show-leak-kinds=all --track-origins=yes --error-exitcode=99"
PASS=0; FAIL=0

run() {
    desc="$1"; shift
    echo "===== $desc ====="
    $VG "$@" > /tmp/vg_out 2> /tmp/vg_err
    rc=$?
    if grep -q "ERROR SUMMARY: 0 errors" /tmp/vg_err && \
       grep -qE "definitely lost: 0 bytes|no leaks are possible|All heap blocks were freed" /tmp/vg_err; then
        echo "  PASS"
        PASS=$((PASS+1))
    else
        echo "  FAIL (rc=$rc)"
        grep -E "ERROR SUMMARY|definitely lost|indirectly lost|possibly lost" /tmp/vg_err
        FAIL=$((FAIL+1))
    fi
}

# Build
make clean && make || { echo "build failed"; exit 1; }

# Prepare test input files
cat > _ok.txt <<EOF
1.0,2.0,3.0
4.0,5.0,6.0
7.0,8.0,9.0
1.5,2.5,3.5
4.5,5.5,6.5

EOF

# --- success paths ---
for f in input_1.txt input_2.txt input_3.txt _ok.txt; do
    [ -f "$f" ] || continue
    for g in sym ddg norm; do
        run "OK: $g $f" ./symnmf $g $f >/dev/null
    done
done

# --- error paths (memory on failure) ---
run "ERR: no args"           ./symnmf
run "ERR: one arg"           ./symnmf sym
run "ERR: too many args"     ./symnmf sym ddg _ok.txt
run "ERR: bad goal"          ./symnmf invalid _ok.txt
run "ERR: symnmf in C"       ./symnmf symnmf _ok.txt
run "ERR: missing file"      ./symnmf sym nonexistent.txt

rm -f _ok.txt
echo
echo "===== TOTAL: $PASS passed, $FAIL failed ====="
[ $FAIL -eq 0 ]

run "OK: py symnmf" valgrind --leak-check=full --error-exitcode=99 \
    python3 symnmf.py 2 symnmf _ok.txt