"""
SymNMF - function-level test suite
Tests EVERY function in EVERY file with various data.
Includes valgrind memory checks for C program.
"""

import subprocess
import sys
import os
import time
import math
import random

# ============================================================
PASS = "\033[92mPASS\033[0m"
FAIL = "\033[91mFAIL\033[0m"
WARN = "\033[93mWARN\033[0m"
BOLD = "\033[1m"
RESET = "\033[0m"
total_tests = 0
passed_tests = 0
failed_tests = []


def run_cmd(cmd, timeout=120):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, shell=True)
        return r.stdout.strip(), r.stderr.strip(), r.returncode
    except subprocess.TimeoutExpired:
        return "", "TIMEOUT", -1
    except Exception as e:
        return "", str(e), -1


def check(name, condition, detail=""):
    global total_tests, passed_tests, failed_tests
    total_tests += 1
    if condition:
        passed_tests += 1
        print(f"  [{PASS}] {name}")
    else:
        failed_tests.append(name)
        print(f"  [{FAIL}] {name}")
        if detail:
            print(f"         {detail[:200]}")


def warn(msg):
    print(f"  [{WARN}] {msg}")


def section(title):
    print(f"\n{BOLD}{'=' * 70}")
    print(f"  {title}")
    print(f"{'=' * 70}{RESET}")


def parse_matrix(text):
    rows = []
    for line in text.strip().split('\n'):
        if line.strip():
            rows.append([float(x) for x in line.strip().split(',')])
    return rows


def matrices_equal(m1, m2, tol=1e-3):
    if len(m1) != len(m2):
        return False
    for i in range(len(m1)):
        if len(m1[i]) != len(m2[i]):
            return False
        for j in range(len(m1[i])):
            if abs(m1[i][j] - m2[i][j]) > tol:
                return False
    return True


def is_symmetric(mat, tol=1e-6):
    n = len(mat)
    for i in range(n):
        if len(mat[i]) != n:
            return False
        for j in range(n):
            if abs(mat[i][j] - mat[j][i]) > tol:
                return False
    return True


def check_4dp(text):
    for line in text.strip().split('\n'):
        for val in line.split(','):
            val = val.strip()
            if '.' not in val:
                return False
            if len(val.split('.')[1]) != 4:
                return False
    return True


def create_file(name, data):
    with open(name, 'w') as f:
        for row in data:
            f.write(','.join(str(x) for x in row) + '\n')


def has_valgrind():
    _, _, c = run_cmd("which valgrind")
    return c == 0


# ============================================================
# MANUAL MATH (for verification)
# ============================================================
def manual_sym(X):
    n = len(X)
    d = len(X[0])
    A = [[0.0]*n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            if i != j:
                dist = sum((X[i][k]-X[j][k])**2 for k in range(d))
                A[i][j] = math.exp(-dist/2.0)
    return A


def manual_ddg(X):
    A = manual_sym(X)
    n = len(A)
    D = [[0.0]*n for _ in range(n)]
    for i in range(n):
        D[i][i] = sum(A[i])
    return D


def manual_norm(X):
    A = manual_sym(X)
    n = len(A)
    deg = [sum(A[i]) for i in range(n)]
    W = [[0.0]*n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            den = math.sqrt(deg[i]) * math.sqrt(deg[j])
            W[i][j] = A[i][j]/den if den > 0 else 0.0
    return W


# ============================================================
# TEST DATA GENERATORS
# ============================================================
def gen_2_clusters_2d():
    """8 points, 2 clear clusters in 2D"""
    return [[1.0,2.0],[1.2,1.8],[0.8,2.2],[1.1,1.9],
            [5.0,5.0],[5.3,4.8],[4.9,5.2],[5.1,4.9]]


def gen_3_clusters_2d():
    """20 points, 3 clusters in 2D"""
    return [[1.0,2.0],[1.2,1.8],[0.8,2.2],[1.1,1.9],[0.9,2.1],[1.3,1.7],[1.0,1.8],
            [5.0,5.0],[5.3,4.8],[4.9,5.2],[5.1,4.9],[5.2,5.1],[4.8,5.3],[5.0,4.7],
            [9.0,1.0],[9.2,0.8],[8.8,1.2],[9.1,0.9],[8.9,1.1],[9.3,0.7]]


def gen_2_points():
    """Minimal: 2 points"""
    return [[0.0, 0.0], [1.0, 1.0]]


def gen_3_points_3d():
    """3 points in 3D"""
    return [[1.0,0.0,0.0],[0.0,1.0,0.0],[0.0,0.0,1.0]]


def gen_close_points():
    """Points very close together"""
    return [[1.0,1.0],[1.001,1.001],[1.002,0.999],[1.0,1.002],
            [1.001,0.998],[1.003,1.001]]


def gen_far_points():
    """Points very far apart"""
    return [[0.0,0.0],[100.0,0.0],[0.0,100.0],[100.0,100.0],
            [50.0,50.0],[200.0,200.0]]


def gen_random_50():
    """50 random points in 5D"""
    random.seed(777)
    return [[random.gauss(0,1) for _ in range(5)] for _ in range(50)]


def gen_1d_points():
    """Points in 1 dimension"""
    return [[1.0],[2.0],[3.0],[10.0],[11.0],[12.0]]


# ============================================================
# TESTS
# ============================================================

def test_build():
    section("1. BUILD & COMPILATION")
    run_cmd("make clean 2>/dev/null")
    run_cmd("rm -f symnmfmodule.cpython-*.so")
    run_cmd("rm -rf build __pycache__")

    out, err, c = run_cmd("make")
    check("make: compiles OK", c == 0, err)
    check("make: symnmf executable exists", os.path.exists("symnmf"))

    run_cmd("make clean")
    out, err, c = run_cmd("make 2>&1")
    check("make: zero warnings", "warning" not in (out+err).lower(), (out+err)[:200])

    out, err, c = run_cmd("python3 setup.py build_ext --inplace")
    check("setup.py: builds OK", c == 0, err[:200])
    so = [f for f in os.listdir('.') if 'symnmfmodule' in f and f.endswith('.so')]
    check("setup.py: .so module created", len(so) > 0)

    required = ['symnmf.py','symnmf.c','symnmfmodule.c','symnmf.h',
                'analysis.py','setup.py','Makefile','kmeans.py']
    for f in required:
        check(f"File exists: {f}", os.path.exists(f))


def test_c_functions(datasets):
    section("2. C PROGRAM — ALL FUNCTIONS (sym, ddg, norm)")

    for name, data in datasets.items():
        fname = f"_test_{name}.txt"
        create_file(fname, data)
        n = len(data)
        print(f"\n  --- {name} ({n} points, {len(data[0])}D) ---")

        # SYM
        out, err, c = run_cmd(f"./symnmf sym {fname}")
        check(f"  sym: runs OK", c == 0 and out != "", err[:100])
        if out:
            mat = parse_matrix(out)
            check(f"  sym: {n}x{n} matrix", len(mat)==n and all(len(r)==n for r in mat))
            check(f"  sym: format %.4f", check_4dp(out))
            check(f"  sym: diagonal=0", all(abs(mat[i][i])<1e-6 for i in range(n)))
            check(f"  sym: symmetric", is_symmetric(mat))
            check(f"  sym: values >= 0", all(mat[i][j]>=-1e-10 for i in range(n) for j in range(n)))
            check(f"  sym: values <= 1", all(mat[i][j]<=1+1e-6 for i in range(n) for j in range(n)))
            manual = manual_sym(data)
            check(f"  sym: matches manual math", matrices_equal(mat, manual))

        # DDG
        out, err, c = run_cmd(f"./symnmf ddg {fname}")
        check(f"  ddg: runs OK", c == 0 and out != "", err[:100])
        if out:
            mat = parse_matrix(out)
            check(f"  ddg: {n}x{n} matrix", len(mat)==n and all(len(r)==n for r in mat))
            check(f"  ddg: format %.4f", check_4dp(out))
            check(f"  ddg: off-diag=0", all(abs(mat[i][j])<1e-6 for i in range(n) for j in range(n) if i!=j))
            check(f"  ddg: diagonal>0", all(mat[i][i]>0 for i in range(n)))
            manual = manual_ddg(data)
            check(f"  ddg: matches manual math", matrices_equal(mat, manual))

        # NORM
        out, err, c = run_cmd(f"./symnmf norm {fname}")
        check(f"  norm: runs OK", c == 0 and out != "", err[:100])
        if out:
            mat = parse_matrix(out)
            check(f"  norm: {n}x{n} matrix", len(mat)==n and all(len(r)==n for r in mat))
            check(f"  norm: format %.4f", check_4dp(out))
            check(f"  norm: diagonal=0", all(abs(mat[i][i])<1e-6 for i in range(n)))
            check(f"  norm: symmetric", is_symmetric(mat))
            check(f"  norm: values >= 0", all(mat[i][j]>=-1e-10 for i in range(n) for j in range(n)))
            check(f"  norm: values <= 1", all(mat[i][j]<=1+1e-6 for i in range(n) for j in range(n)))
            manual = manual_norm(data)
            check(f"  norm: matches manual math", matrices_equal(mat, manual))

        os.remove(fname)


def test_c_errors():
    section("3. C PROGRAM — ERROR HANDLING")
    create_file("_err.txt", [[1.0,2.0],[3.0,4.0]])

    tests = [
        ("no args",        "./symnmf"),
        ("one arg",        "./symnmf sym"),
        ("too many args",  "./symnmf sym ddg _err.txt"),
        ("invalid goal",   "./symnmf invalid _err.txt"),
        ("symnmf goal",    "./symnmf symnmf _err.txt"),
        ("missing file",   "./symnmf sym nonexistent_xyz.txt"),
        ("empty string",   './symnmf "" _err.txt'),
    ]
    for desc, cmd in tests:
        out, _, _ = run_cmd(cmd)
        check(f"{desc}: An Error Has Occurred", "An Error Has Occurred" in out)

    os.remove("_err.txt")


def test_python_functions(datasets):
    section("4. PYTHON PROGRAM — sym, ddg, norm")

    for name, data in datasets.items():
        fname = f"_test_{name}.txt"
        create_file(fname, data)
        n = len(data)
        print(f"\n  --- {name} ({n} pts) ---")

        for goal in ["sym", "ddg", "norm"]:
            out, err, c = run_cmd(f"python3 symnmf.py 2 {goal} {fname}")
            check(f"  py {goal}: runs OK", c == 0 and out != "", err[:100])
            if out:
                check(f"  py {goal}: format %.4f", check_4dp(out))

        os.remove(fname)


def test_python_symnmf(datasets):
    section("5. PYTHON PROGRAM — symnmf (optimization)")

    for name, data in datasets.items():
        if len(data) < 4:
            continue
        fname = f"_test_{name}.txt"
        create_file(fname, data)
        n = len(data)

        for k in [2, 3]:
            if k >= n:
                continue
            print(f"\n  --- {name}, k={k} ---")
            out, err, c = run_cmd(f"python3 symnmf.py {k} symnmf {fname}")
            check(f"  symnmf k={k}: runs OK", c == 0 and out != "", err[:100])
            if out:
                mat = parse_matrix(out)
                check(f"  symnmf: {n} rows", len(mat) == n)
                check(f"  symnmf: {k} cols", all(len(r) == k for r in mat))
                check(f"  symnmf: values >= 0", all(mat[i][j]>=-1e-10 for i in range(len(mat)) for j in range(len(mat[0]))))
                check(f"  symnmf: format %.4f", check_4dp(out))
                labels = [r.index(max(r)) for r in mat]
                check(f"  symnmf: multiple clusters used", len(set(labels)) >= 2)

        os.remove(fname)


def test_python_errors():
    section("6. PYTHON PROGRAM — ERROR HANDLING")
    create_file("_perr.txt", [[1.0,2.0],[3.0,4.0],[5.0,6.0]])

    tests = [
        ("no args",        "python3 symnmf.py"),
        ("1 arg",          "python3 symnmf.py 2"),
        ("2 args",         "python3 symnmf.py 2 sym"),
        ("invalid goal",   "python3 symnmf.py 2 invalid _perr.txt"),
        ("k=abc",          "python3 symnmf.py abc sym _perr.txt"),
        ("missing file",   "python3 symnmf.py 2 sym nonexistent_xyz.txt"),
    ]
    for desc, cmd in tests:
        out, err, c = run_cmd(cmd)
        check(f"{desc}: An Error Has Occurred",
              "An Error Has Occurred" in out or "An Error Has Occurred" in err)

    os.remove("_perr.txt")


def test_c_vs_python(datasets):
    section("7. C vs PYTHON CONSISTENCY")

    for name, data in datasets.items():
        fname = f"_test_{name}.txt"
        create_file(fname, data)
        print(f"\n  --- {name} ---")

        for goal in ["sym", "ddg", "norm"]:
            c_out, _, cc = run_cmd(f"./symnmf {goal} {fname}")
            p_out, _, pc = run_cmd(f"python3 symnmf.py 2 {goal} {fname}")
            if cc == 0 and pc == 0 and c_out and p_out:
                check(f"  {goal}: C == Python",
                      matrices_equal(parse_matrix(c_out), parse_matrix(p_out)))
            else:
                check(f"  {goal}: both ran", False)

        os.remove(fname)


def test_analysis(datasets):
    section("8. ANALYSIS.PY")

    for name, data in datasets.items():
        if len(data) < 6:
            continue
        fname = f"_test_{name}.txt"
        create_file(fname, data)

        for k in [2, 3]:
            out, err, c = run_cmd(f"python3 analysis.py {k} {fname}")
            check(f"analysis {k} {name}: runs OK", c == 0 and out != "", err[:100])
            if out:
                lines = out.strip().split('\n')
                check(f"  exactly 2 lines", len(lines) == 2)
                has_nmf = any(l.startswith('nmf:') for l in lines)
                has_km = any(l.startswith('kmeans:') for l in lines)
                check(f"  has nmf: line", has_nmf)
                check(f"  has kmeans: line", has_km)
                for line in lines:
                    if ':' in line:
                        lbl = line.split(':')[0].strip()
                        val = float(line.split(':')[1].strip())
                        check(f"  {lbl} in [-1,1]: {val:.4f}", -1 <= val <= 1)
                        dp = line.split(':')[1].strip().split('.')[1] if '.' in line.split(':')[1] else ""
                        check(f"  {lbl}: 4 decimal places", len(dp) == 4)

        os.remove(fname)


def test_reference():
    section("9. REFERENCE RESULTS")

    ref = {
        ('input_1.txt',2):(0.8856,0.8856), ('input_1.txt',3):(0.5957,0.5957),
        ('input_1.txt',4):(0.4944,0.5154), ('input_1.txt',5):(0.2866,0.4556),
        ('input_1.txt',6):(0.2859,0.4619), ('input_1.txt',7):(0.2192,0.4611),
        ('input_1.txt',8):(0.4522,0.4571), ('input_1.txt',9):(0.2316,0.4583),
        ('input_1.txt',10):(0.2215,0.4596),
        ('input_2.txt',2):(0.1938,0.3481), ('input_2.txt',3):(0.2714,0.4789),
        ('input_2.txt',4):(0.3416,0.4875), ('input_2.txt',5):(0.4775,0.5725),
        ('input_2.txt',6):(0.6272,0.6820), ('input_2.txt',7):(0.5469,0.7491),
        ('input_2.txt',8):(0.6637,0.6475), ('input_2.txt',9):(0.5449,0.5625),
        ('input_2.txt',10):(0.2127,0.4820),
        ('input_3.txt',2):(0.0878,0.3128), ('input_3.txt',3):(0.0715,0.3395),
        ('input_3.txt',4):(0.1439,0.4091),
    }
    tested = 0
    for (f,k),(rn,rk) in ref.items():
        if not os.path.exists(f):
            continue
        tested += 1
        out,err,c = run_cmd(f"python3 analysis.py {k} {f}")
        if c != 0 or not out:
            check(f"k={k} {f}", False, err[:100])
            continue
        ns = ks = None
        for l in out.strip().split('\n'):
            if l.startswith('nmf:'): ns = float(l.split(':')[1])
            elif l.startswith('kmeans:'): ks = float(l.split(':')[1])
        check(f"k={k} {f}: nmf={ns} ref={rn}", ns is not None and abs(ns-rn)<0.001)
        check(f"k={k} {f}: km={ks} ref={rk}", ks is not None and abs(ks-rk)<0.001)

    if tested == 0:
        warn("No reference files found (input_1/2/3.txt)")


def test_valgrind(datasets):
    section("10. VALGRIND — MEMORY LEAK CHECK")

    if not has_valgrind():
        warn("valgrind not installed. Run: sudo apt-get install valgrind")
        warn("Skipping all memory tests.")
        return

    vg = "valgrind --leak-check=full --show-leak-kinds=all --error-exitcode=99"

    for name, data in list(datasets.items())[:4]:
        fname = f"_test_{name}.txt"
        create_file(fname, data)
        print(f"\n  --- {name} ({len(data)} pts) ---")

        for goal in ["sym", "ddg", "norm"]:
            _, err, c = run_cmd(f"{vg} ./symnmf {goal} {fname}", timeout=180)
            no_leak = ("no leaks are possible" in err or
                       "All heap blocks were freed" in err or
                       "definitely lost: 0 bytes" in err)
            no_err = "ERROR SUMMARY: 0 errors" in err
            check(f"  vg {goal}: no leaks", no_leak,
                  "" if no_leak else "Leak detected")
            check(f"  vg {goal}: no errors", no_err,
                  "" if no_err else "Memory error")

        os.remove(fname)

    # Error paths
    print(f"\n  --- Error paths ---")
    create_file("_vg_err.txt", [[1.0,2.0],[3.0,4.0]])

    err_cmds = [
        ("missing file",  f"{vg} ./symnmf sym nonexistent.txt"),
        ("invalid goal",  f"{vg} ./symnmf blah _vg_err.txt"),
        ("no args",       f"{vg} ./symnmf"),
        ("symnmf in C",   f"{vg} ./symnmf symnmf _vg_err.txt"),
    ]
    for desc, cmd in err_cmds:
        _, err, c = run_cmd(cmd, timeout=60)
        no_leak = ("no leaks are possible" in err or
                   "All heap blocks were freed" in err or
                   "definitely lost: 0 bytes" in err)
        check(f"  vg error ({desc}): no leaks", no_leak)

    os.remove("_vg_err.txt")


def test_code_quality():
    section("11. CODE QUALITY")

    # symnmf.c checks
    with open("symnmf.c") as f:
        c_code = f.read()
    c_lines = c_code.split('\n')

    # No // comments
    has_cpp = False
    for line in c_lines:
        code_part = line.split('"')[0] if '"' in line else line
        if '//' in code_part:
            has_cpp = True
    check("symnmf.c: no // comments (C89)", not has_cpp)

    # %.4f present
    check('symnmf.c: uses "%.4f"', '"%.4f"' in c_code)

    # Error message present
    check('symnmf.c: "An Error Has Occurred"', '"An Error Has Occurred' in c_code)

    # Check function lengths (rough)
    in_func = False
    brace_depth = 0
    func_start = 0
    func_name = ""
    long_funcs = []
    for i, line in enumerate(c_lines):
        stripped = line.strip()
        if not in_func:
            if ('{' in stripped and '(' in c_lines[max(0,i-1)]+stripped
                    and not stripped.startswith('/*') and not stripped.startswith('*')
                    and not stripped.startswith('if') and not stripped.startswith('for')
                    and not stripped.startswith('while') and not stripped.startswith('else')):
                in_func = True
                func_start = i
                brace_depth = stripped.count('{') - stripped.count('}')
                parts = (c_lines[max(0,i-1)]+' '+stripped).split('(')[0].split()
                func_name = parts[-1] if parts else "?"
        else:
            brace_depth += stripped.count('{') - stripped.count('}')
            if brace_depth <= 0:
                length = i - func_start + 1
                if length > 40:
                    long_funcs.append(f"{func_name}({length})")
                in_func = False

    check("symnmf.c: all functions <= 40 lines", len(long_funcs)==0,
          f"Too long: {', '.join(long_funcs)}" if long_funcs else "")

    # symnmfmodule.c checks
    with open("symnmfmodule.c") as f:
        mod_lines = f.readlines()
    check("symnmfmodule.c: #define PY_SSIZE_T_CLEAN first",
          mod_lines[0].strip() == "#define PY_SSIZE_T_CLEAN")
    check("symnmfmodule.c: #include <Python.h>",
          any("Python.h" in l for l in mod_lines[:3]))

    # Makefile checks
    with open("Makefile") as f:
        mk = f.read()
    for flag in ["-ansi", "-Wall", "-Wextra", "-Werror", "-pedantic-errors"]:
        check(f"Makefile: {flag}", flag in mk)

    # Python checks
    with open("symnmf.py") as f:
        py = f.read()
    check("symnmf.py: np.random.seed(1234)", "np.random.seed(1234)" in py)
    check("symnmf.py: %.4f", "%.4f" in py)
    check('symnmf.py: "An Error Has Occurred"', "An Error Has Occurred" in py)
    check('symnmf.py: if __name__', 'if __name__' in py)

    with open("analysis.py") as f:
        an = f.read()
    check("analysis.py: np.random.seed(1234)", "np.random.seed(1234)" in an)
    check("analysis.py: silhouette_score", "silhouette_score" in an)
    check("analysis.py: %.4f", "%.4f" in an)


def test_edge_math():
    section("12. MATHEMATICAL EDGE CASES")

    # 2 identical-distance points from origin
    data = [[1.0, 0.0], [0.0, 1.0]]
    create_file("_edge1.txt", data)
    out, _, c = run_cmd("./symnmf sym _edge1.txt")
    if c == 0 and out:
        mat = parse_matrix(out)
        # dist^2 = 1+1 = 2, exp(-2/2) = exp(-1)
        expected = math.exp(-1.0)
        check(f"Equidistant: a_01 = exp(-1) = {expected:.4f}",
              abs(mat[0][1] - expected) < 1e-3)
        check(f"Equidistant: a_01 == a_10 (symmetric)", abs(mat[0][1]-mat[1][0]) < 1e-10)

    # Verify ddg = sum of sym rows
    data = gen_2_clusters_2d()
    create_file("_edge2.txt", data)
    sym_out, _, _ = run_cmd("./symnmf sym _edge2.txt")
    ddg_out, _, _ = run_cmd("./symnmf ddg _edge2.txt")
    if sym_out and ddg_out:
        sym_mat = parse_matrix(sym_out)
        ddg_mat = parse_matrix(ddg_out)
        n = len(sym_mat)
        sums_match = all(abs(sum(sym_mat[i]) - ddg_mat[i][i]) < 1e-2 for i in range(n))
        check("ddg diagonal = sum of sym rows", sums_match)

    # Verify norm: W_ij = A_ij / (sqrt(d_i)*sqrt(d_j))
    norm_out, _, _ = run_cmd("./symnmf norm _edge2.txt")
    if sym_out and ddg_out and norm_out:
        norm_mat = parse_matrix(norm_out)
        n = len(sym_mat)
        consistent = True
        for i in range(n):
            for j in range(n):
                if i != j:
                    expected = sym_mat[i][j] / (math.sqrt(ddg_mat[i][i]) * math.sqrt(ddg_mat[j][j]))
                    if abs(norm_mat[i][j] - expected) > 1e-3:
                        consistent = False
        check("norm = sym / (sqrt(d_i)*sqrt(d_j))", consistent)

    # Row sums of norm should be ~1 (for well-connected graphs)
    if norm_out:
        norm_mat = parse_matrix(norm_out)
        row_sums = [sum(norm_mat[i]) for i in range(len(norm_mat))]
        # Not exactly 1, but should be consistent
        check("norm: row sums are consistent",
              max(row_sums) - min(row_sums) < 1.0)

    for f in ["_edge1.txt", "_edge2.txt"]:
        if os.path.exists(f):
            os.remove(f)


def test_reproducibility():
    section("13. REPRODUCIBILITY (seed=1234)")

    data = gen_2_clusters_2d()
    create_file("_repro.txt", data)

    # Run symnmf twice, should get same result
    out1, _, c1 = run_cmd("python3 symnmf.py 2 symnmf _repro.txt")
    out2, _, c2 = run_cmd("python3 symnmf.py 2 symnmf _repro.txt")
    check("symnmf: reproducible (same seed)", c1==0 and c2==0 and out1==out2)

    # Run analysis twice
    out1, _, c1 = run_cmd("python3 analysis.py 2 _repro.txt")
    out2, _, c2 = run_cmd("python3 analysis.py 2 _repro.txt")
    check("analysis: reproducible (same seed)", c1==0 and c2==0 and out1==out2)

    os.remove("_repro.txt")


# ============================================================
# MAIN
# ============================================================
def main():
    global total_tests, passed_tests, failed_tests
    start = time.time()

    print(f"\n{BOLD}{'#' * 70}")
    print(f"#{'SymNMF - function-level test suite':^68}#")
    print(f"{'#' * 70}{RESET}")

    datasets = {
        "2clusters_2d": gen_2_clusters_2d(),
        "3clusters_2d": gen_3_clusters_2d(),
        "2points":      gen_2_points(),
        "3pts_3d":      gen_3_points_3d(),
        "close_pts":    gen_close_points(),
        "far_pts":      gen_far_points(),
        "random_50_5d": gen_random_50(),
        "1d_points":    gen_1d_points(),
    }

    print(f"\nDatasets: {', '.join(f'{k}({len(v)}pts)' for k,v in datasets.items())}")

    test_build()
    test_c_functions(datasets)
    test_c_errors()
    test_python_functions(datasets)
    test_python_symnmf(datasets)
    test_python_errors()
    test_c_vs_python(datasets)
    test_analysis(datasets)
    test_reference()
    test_valgrind(datasets)
    test_code_quality()
    test_edge_math()
    test_reproducibility()

    elapsed = time.time() - start

    print(f"\n{BOLD}{'#' * 70}")
    print(f"  RESULTS: {passed_tests}/{total_tests} tests ({elapsed:.1f}s)")
    if passed_tests == total_tests:
        print(f"  \033[92m*** ALL {total_tests} TESTS PASSED! ***\033[0m")
    else:
        print(f"  \033[91m{total_tests - passed_tests} FAILED:\033[0m")
        for ft in failed_tests:
            print(f"    - {ft}")
    print(f"{'#' * 70}{RESET}")


if __name__ == '__main__':
    main()




















































































































