#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include "symnmf.h"



/* Convert Python list of lists to C matrix (double**) */
static double** pylist_to_matrix(PyObject* pylist, int* rows, int* cols) {
    int i, j;
    double** mat;
    PyObject* row;
    PyObject* item;
    if (!PyList_Check(pylist))
        return NULL;
    if (PyList_Size(pylist) == 0)
        return NULL;
    *rows = (int)PyList_Size(pylist);
    row = PyList_GetItem(pylist, 0);
    if (!PyList_Check(row))
        return NULL;
    if (PyList_Size(row) == 0)
        return NULL;
    *cols = (int)PyList_Size(row);
    mat = alloc_matrix(*rows, *cols);
    if (mat == NULL)
        return NULL;

    for (i = 0; i < *rows; i++) {
        row = PyList_GetItem(pylist, i);
        if (!PyList_Check(row) || PyList_Size(row) != *cols) {
            free_matrix(mat, i);
            return NULL;
        }
        for (j = 0; j < *cols; j++) {
            item = PyList_GetItem(row, j);
            mat[i][j] = PyFloat_AsDouble(item);
            if (PyErr_Occurred()) {
                free_matrix(mat, i + 1);
                return NULL;
            }
        }
    }
    return mat;
}


/* Convert C matrix (double**) to Python list of lists */
static PyObject* matrix_to_pylist(double** mat, int rows, int cols) {
    int i, j;
    PyObject* outer_list;
    PyObject* inner_list;

    outer_list = PyList_New(rows);
    if (outer_list == NULL) return NULL;

    for(i = 0; i < rows; i++) {
        inner_list = PyList_New(cols);
        if (inner_list == NULL) {
            Py_DECREF(outer_list);
            return NULL;
        }
        for(j = 0; j < cols; j++) {
            PyList_SetItem(inner_list, j, PyFloat_FromDouble(mat[i][j]));
        }
        PyList_SetItem(outer_list, i, inner_list);
    }
    return outer_list;
}


/* Wrapper for sym(): compute similarity matrix */
static PyObject* py_sym(PyObject* self, PyObject* args) {
    PyObject* pylist;
    double** X;
    double** result;
    PyObject* py_result;
    int n, d;

    (void)self;
    if (!PyArg_ParseTuple(args, "O", &pylist)) return NULL;

    X = pylist_to_matrix(pylist, &n, &d);
    if (X == NULL) { PyErr_SetString(PyExc_RuntimeError, "An Error Has Occurred"); return NULL; }

    result = sym(X, n, d);
    free_matrix(X, n);
    if (result == NULL) {
        PyErr_SetString(PyExc_RuntimeError, "An Error Has Occurred");
        return NULL;
    }

    py_result = matrix_to_pylist(result, n, n);
    free_matrix(result, n);
    return py_result;
}

/* Wrapper for ddg(): compute diagonal degree matrix */
static PyObject* py_ddg(PyObject* self, PyObject* args) {
    PyObject* pylist;
    double** X;
    double** result;
    PyObject* py_result;
    int n, d;

    (void)self;
    if (!PyArg_ParseTuple(args, "O", &pylist)) return NULL;

    X = pylist_to_matrix(pylist, &n, &d);
    if (X == NULL) { PyErr_SetString(PyExc_RuntimeError, "An Error Has Occurred"); return NULL; }

    result = ddg(X, n, d);
    free_matrix(X, n);
    if (result == NULL) {
        PyErr_SetString(PyExc_RuntimeError, "An Error Has Occurred");
        return NULL;
    }

    py_result = matrix_to_pylist(result, n, n);
    free_matrix(result, n);
    return py_result;
}


/* Wrapper for norm(): compute normalized similarity matrix */
static PyObject* py_norm(PyObject* self, PyObject* args) {
    PyObject* pylist;
    double** X;
    double** result;
    PyObject* py_result;
    int n, d;

    (void)self;
    if (!PyArg_ParseTuple(args, "O", &pylist)) return NULL;

    X = pylist_to_matrix(pylist, &n, &d);
    if (X == NULL) { PyErr_SetString(PyExc_RuntimeError, "An Error Has Occurred"); return NULL; }

    result = norm(X, n, d);
    free_matrix(X, n);
    if (result == NULL) {
        PyErr_SetString(PyExc_RuntimeError, "An Error Has Occurred");
        return NULL;
    }

    py_result = matrix_to_pylist(result, n, n);
    free_matrix(result, n);
    return py_result;
}


/* Wrapper for symnmf(): optimize H given W */
static PyObject* py_symnmf(PyObject* self, PyObject* args) {
    PyObject* py_H;
    PyObject* py_W;
    double** H;
    double** W;
    double** result;
    PyObject* py_result;
    int n, k, w_rows, w_cols;

    (void)self;
    if (!PyArg_ParseTuple(args, "OO", &py_H, &py_W)) return NULL;

    H = pylist_to_matrix(py_H, &n, &k);
    if (H == NULL) { PyErr_SetString(PyExc_RuntimeError, "An Error Has Occurred"); return NULL; }

    W = pylist_to_matrix(py_W, &w_rows, &w_cols);
    if (W == NULL) {
        free_matrix(H, n);
        PyErr_SetString(PyExc_RuntimeError, "An Error Has Occurred");
        return NULL;
    }

    result = symnmf(H, W, n, k);
    free_matrix(W, w_rows);
    if (result == NULL) {
        PyErr_SetString(PyExc_RuntimeError, "An Error Has Occurred");
        return NULL;
    }

    py_result = matrix_to_pylist(result, n, k);
    free_matrix(result, n);
    return py_result;
}


/* Method table: register functions available in Python */
static PyMethodDef methods[] = {
    {"sym",    py_sym,    METH_VARARGS, "Compute similarity matrix"},
    {"ddg",    py_ddg,    METH_VARARGS, "Compute degree matrix"},
    {"norm",   py_norm,   METH_VARARGS, "Compute normalized similarity"},
    {"symnmf", py_symnmf, METH_VARARGS, "Perform SymNMF optimization"},
    {NULL, NULL, 0, NULL}
};

/* Module definition */
static struct PyModuleDef moduledef = {
    PyModuleDef_HEAD_INIT, "symnmfmodule", NULL, -1, methods
};

/* Module initialization — called when Python does 'import symnmfmodule' */
PyMODINIT_FUNC PyInit_symnmfmodule(void) {
    return PyModule_Create(&moduledef);
}