#ifndef SYMNMF_H
#define SYMNMF_H

/* Allocating memory for matrix rows x cols */
double** alloc_matrix(int rows, int cols);

/* freeing memory of matrix */
void free_matrix(double** mat, int rows);

/* Compute similarity matrix A from data points X (n points, d dimensions) */
double** sym(double** X, int n, int d);

/* Compute diagonal degree matrix D from data points X */
double** ddg(double** X, int n, int d);

/* Compute normalized similarity matrix W from data points X */
double** norm(double** X, int n, int d);

/*
 * Optimize H: input — initial H(n x k), W(n x n).
 * NOTE: This function takes ownership of H — the caller must NOT
 * free H after calling this function. The returned pointer is
 * the optimized matrix (may differ from the original H).
 */
double** symnmf(double** H, double** W, int n, int k);

/* Print matrix to stdout (%.4f, comma-separated) */
void print_matrix(double** mat, int rows, int cols);

#endif