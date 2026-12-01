# SymNMF Clustering

Symmetric Non-negative Matrix Factorization (SymNMF) for graph-based clustering:
a C core exposed to Python through a custom C extension, compared against K-means
using the silhouette score.

## How it works

1. **Similarity matrix** `A`: `a_ij = exp(-||x_i - x_j||² / 2)`, `a_ii = 0`
2. **Degree matrix** `D`: diagonal, `d_i = Σ_j a_ij`
3. **Normalized similarity** `W = D^(-1/2) · A · D^(-1/2)`
4. **Optimization**: find `H ≥ 0` (n×k) minimizing `||W − HHᵀ||²_F` using the
   multiplicative update rule (β = 0.5), until `||H(t+1) − H(t)||²_F < 1e-4`
   or 300 iterations. `H` is initialized uniformly in `[0, 2·√(mean(W)/k)]`.
5. **Clustering**: each point is assigned to the argmax of its row in `H`.

## Project structure

| File | Purpose |
|------|---------|
| `symnmf.c`, `symnmf.h` | C implementation + C command-line program |
| `symnmfmodule.c` | Python C extension (`symnmfmodule`) wrapping the C core |
| `symnmf.py` | Python command-line interface |
| `analysis.py` | SymNMF vs. K-means comparison (silhouette score) |
| `kmeans.py` | K-means implementation used by `analysis.py` |
| `generate_results.py` | Runs `analysis.py` for several `k` values → `results.csv` |
| `tests/` | Test suites, Valgrind script, sample inputs and expected outputs |

## Build

Requirements: `gcc`, Python 3, NumPy, scikit-learn (for `analysis.py`), Valgrind (for memory tests).

```bash
make                                   # C executable ./symnmf
python3 setup.py build_ext --inplace   # Python extension symnmfmodule
```

The C code compiles with `-ansi -Wall -Wextra -Werror -pedantic-errors`.

## Usage

Input files contain one data point per line, coordinates separated by commas.

```bash
./symnmf <sym|ddg|norm> input_1.txt
python3 symnmf.py <k> <symnmf|sym|ddg|norm> input_1.txt
python3 analysis.py <k> input_1.txt
python3 generate_results.py
```

## Testing

Run from the project root:

```bash
python3 tests/test_full_suite.py   # build, C & Python CLIs, C↔Python consistency, analysis, Valgrind
python3 tests/test_functions.py    # function-level checks on varied datasets
python3 tests/test_assignment.py   # assignment requirements
bash tests/valgrind_test.sh        # memory checks for every C code path
```

`test_assignment.py` covers the assignment spec (246/246). The other suites add synthetic stress cases beyond the spec; a few edge inputs (e.g. 2 points, degenerate clusters) are rejected by design.

## Results

`results.csv` contains silhouette scores for SymNMF and K-means on the sample
inputs for k = 2…10. On these datasets K-means usually scores equal to or higher
than SymNMF.

---
Final project for the Software Project course at Tel Aviv University.
