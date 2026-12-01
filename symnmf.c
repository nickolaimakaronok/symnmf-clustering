#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
#include "symnmf.h"


/* input helper prototypes */
static int is_blank_line(const char* s);
static int grow_char_buffer(char** buf, int* cap);
static char* read_line_dynamic(FILE* f, int* status);
static int grow_double_buffer(double** row, int* cap);
static void skip_spaces(char** p);
static int parse_value(char** p, double* row, int* col);
static int consume_separator(char** p);
static double* finalize_row(double* row, int col, int* d);
static int grow_rows(double*** rows, int* cap);
static int append_row(double*** rows, int* n, int* cap, double* row);
static double** read_error(FILE* f, double** rows, double* row, int n);
static double** compute_goal(const char* goal, double** X, int n, int d);


/* Return 1 if the string contains only whitespace, 0 otherwise. */
static int is_blank_line(const char* s) {
    while (*s != '\0') {
        if (*s != ' ' && *s != '\t' && *s != '\r')
            return 0;
        s++;
    }
    return 1;
}

/* Double the capacity of a character buffer.
 * Return 1 on success and 0 on allocation failure.
 */
static int grow_char_buffer(char** buf, int* cap) {
    char* tmp;
    *cap *= 2;
    tmp = (char*)realloc(*buf, (*cap) * sizeof(char));
    if (tmp == NULL)
        return 0;
    *buf = tmp;
    return 1;
}


/* Read one full line using a dynamically resized buffer.
 * Set status to 1 on success, 0 on EOF, and -1 on error.
 */
static char* read_line_dynamic(FILE* f, int* status) {
    char* buf;
    int cap, len, ch;

    cap = 1024;
    len = 0;
    buf = (char*)malloc(cap * sizeof(char));
    if (buf == NULL) {
        *status = -1;
        return NULL;
    }
    while ((ch = fgetc(f)) != EOF) {
        if (len + 1 >= cap && !grow_char_buffer(&buf, &cap)) {
            free(buf);
            *status = -1;
            return NULL;
        }
        if (ch == '\n')
            break;
        buf[len++] = (char)ch;
    }
    if (ch == EOF && len == 0) {
        free(buf);
        *status = 0;
        return NULL;
    }
    buf[len] = '\0';
    *status = ferror(f) ? -1 : 1;
    return buf;
}

/* Double the capacity of a double array.
 * Return 1 on success and 0 on allocation failure.
 */
static int grow_double_buffer(double** row, int* cap) {
    double* tmp;

    *cap *= 2;
    tmp = (double*)realloc(*row, (*cap) * sizeof(double));
    if (tmp == NULL)
        return 0;
    *row = tmp;
    return 1;
}


/* Parse one double value and store it in the row.
 * Return 1 on success and 0 on invalid numeric input.
 */
static int parse_value(char** p, double* row, int* col) {
    char* end;

    row[*col] = strtod(*p, &end);
    if (end == *p)
        return 0;
    *p = end;
    (*col)++;
    return 1;
}

/* Skip spaces, tabs, and carriage returns. */
static void skip_spaces(char** p) {
    while (**p == ' ' || **p == '\t' || **p == '\r')
        (*p)++;
}


/* Consume a comma separator if more input exists.
 * Return 1 on success and 0 on invalid line format.
 */
static int consume_separator(char** p) {
    skip_spaces(p);
    if (**p == '\0')
        return 1;
    if (**p != ',')
        return 0;
    (*p)++;
    skip_spaces(p);
    return (**p != '\0');
}

/* Validate the parsed row and shrink it to the exact size.
 * If d is 0, set it from the first parsed line.
 */
static double* finalize_row(double* row, int col, int* d) {
    double* tmp;

    if (col == 0 || (*d != 0 && col != *d)) {
        free(row);
        return NULL;
    }
    if (*d == 0)
        *d = col;
    tmp = (double*)realloc(row, col * sizeof(double));
    if (tmp != NULL)
        row = tmp;
    return row;
}


/* Parse one comma-separated line into an array of doubles.
 * Return NULL on invalid input or allocation failure.
 */
static double* parse_line(char* line, int* d) {
    double* row;
    char* p;
    int col, cap;

    cap = (*d == 0) ? 8 : *d;
    col = 0;
    p = line;
    row = (double*)malloc(cap * sizeof(double));
    if (row == NULL)
        return NULL;
    while (1) {
        skip_spaces(&p);
        if (*p == '\0')
            break;
        if (col == cap && !grow_double_buffer(&row, &cap)) {
            free(row);
            return NULL;
        }
        if (!parse_value(&p, row, &col) || !consume_separator(&p)) {
            free(row);
            return NULL;
        }
    }
    return finalize_row(row, col, d);
}



/* Double the capacity of the row pointer array.
 * Return 1 on success and 0 on allocation failure.
 */
static int grow_rows(double*** rows, int* cap) {
    double** tmp;

    *cap *= 2;
    tmp = (double**)realloc(*rows, (*cap) * sizeof(double*));
    if (tmp == NULL)
        return 0;
    *rows = tmp;
    return 1;
}

/* Append one parsed row to the matrix.
 * Return 1 on success and 0 on allocation failure.
 */
static int append_row(double*** rows, int* n, int* cap, double* row) {
    if (*n == *cap && !grow_rows(rows, cap))
        return 0;
    (*rows)[*n] = row;
    (*n)++;
    return 1;
}

/* Release all resources allocated during file reading.
 * Return NULL to simplify error handling in read_data.
 */
static double** read_error(FILE* f, double** rows, double* row, int n) {
    if (row != NULL)
        free(row);
    if (rows != NULL)
        free_matrix(rows, n);
    if (f != NULL)
        fclose(f);
    return NULL;
}



/* Read all data points from a CSV file in a single pass.
 * Update n and d through the given pointers.
 */
double** read_data(const char* filename, int* n, int* d) {
    FILE* f;
    double** rows;
    double* row;
    char* line;
    int cap, status;

    f = fopen(filename, "r");
    if (f == NULL)
        return NULL;
    cap = 8;
    *n = 0;
    *d = 0;
    rows = (double**)malloc(cap * sizeof(double*));
    if (rows == NULL)
        return read_error(f, NULL, NULL, 0);
    while (1) {
        line = read_line_dynamic(f, &status);
        if (status <= 0)
            break;
        if (is_blank_line(line)) {
            free(line);
            continue;
        }
        row = parse_line(line, d);
        free(line);
        if (row == NULL || !append_row(&rows, n, &cap, row))
            return read_error(f, rows, row, *n);
    }
    fclose(f);
    if (status < 0 || *n == 0) {
        free_matrix(rows, *n);
        return NULL;
    }
    return rows;
}

/* Allocating memory for matrix rows x cols */
double** alloc_matrix(int rows, int cols) {
    int i;
    double** mat = (double**)calloc(rows, sizeof(double*));
    if (mat == NULL) return NULL;
    for(i = 0; i < rows; i++) {
        mat[i] = (double*)calloc(cols, sizeof(double));
        if (mat[i] == NULL){
            free_matrix(mat, i);  /* free first i rows */
            return NULL;
        }
    }
    return mat;
}

/* freeing memory of matrix */
void free_matrix(double** mat, int rows) {
    int i;
    if (mat == NULL) return;
    for(i = 0; i < rows; i++) {
        free(mat[i]);
    }
    free(mat);
}


/* Print matrix to stdout (%.4f, comma-separated) */
void print_matrix(double** mat, int rows, int cols) {
    int i, j;
    for(i = 0; i < rows; i++) {
        for(j = 0; j < cols; j++) {
            if (j > 0) printf(",");
            printf("%.4f", mat[i][j]);
        }
        printf("\n");
    }
}


/* Multiplying matrices */
static double** mult_matrices(double** A, double** B, int r1, int c1, int c2) {
    int i, j, k;
    double** result = alloc_matrix(r1, c2);
    if (result == NULL) return NULL;
    for(i = 0; i <r1; i++) {
        for(j = 0; j < c2; j++) {
            for(k = 0; k < c1; k++) {
                result[i][j] += A[i][k] * B[k][j];
            }
        }
    }
    return result;
}

/* Transpose a matrix (rows x cols) -> (cols x rows) */
static double** transpose(double** mat, int rows, int cols) {
    int i, j;
    double** result = alloc_matrix(cols, rows);
    if (result == NULL) return NULL;
    for(i = 0; i<rows; i++) {
        for(j = 0; j<cols; j++) {
            result[j][i] = mat[i][j];
        }
    }
    return result;
}



/*
 * Compute similarity matrix A (n x n) from data points X (n x d).
 * a_ij = exp(-||x_i - x_j||^2 / 2.0) for i != j, a_ii = 0
 */
double** sym(double** X, int n, int d) {
    int i, j, k;
    double dist, diff;
    double** A = alloc_matrix(n, n);
    if(A == NULL) return NULL;

    for(i = 0; i < n; i++) {
        for(j = 0; j < n; j++) {
            if(i == j) {
                A[i][j] = 0.0;
            } else {
                dist = 0.0;
                for(k = 0; k < d; k++) {
                    diff = X[i][k] - X[j][k];
                    dist += diff*diff;
                }
                A[i][j] = exp(-dist / 2.0);
            }
        }
    }
    return A;
}


/*
 * Compute diagonal degree matrix D (n x n) from data points X.
 * D_ii = sum of row i of similarity matrix A, off-diagonal = 0
 */

 double** ddg(double** X, int n, int d) {
    int i, j;
    double sum;
    double** A = sym(X, n, d);
    double** D;
    if (A == NULL) return NULL;

    D = alloc_matrix(n, n);
    if (D == NULL) { 
        free_matrix(A, n); /*freeing A in case of D allocation failure*/
        return NULL;
    }

    for(i = 0; i < n; i++) {
        sum = 0.0;
        for(j = 0; j < n; j++) {
            sum += A[i][j];
        }
        D[i][i] = sum; /*diagonal -> sums and not digonal -> zeros */
    }

    free_matrix(A, n);
    return D;
}


/*
 * Compute normalized similarity matrix W = D^(-1/2) * A * D^(-1/2).
 * Optimized: W_ij = A_ij / (sqrt(d_i) * sqrt(d_j))
 */
double** norm(double** X, int n, int d) {
    int i, j;
    double** A = sym(X, n, d);
    double** W;
    double* degrees;
    double den;  
    if (A == NULL) return NULL;

    degrees = (double*)calloc(n, sizeof(double)); /* Computing row sums (degrees) to save RAM memory making 1-D Array of diagonal values */
    if (degrees == NULL) {
        free_matrix(A, n);
        return NULL;
    }
    for(i = 0; i < n; i++) {
        for(j = 0; j < n; j++) {
            degrees[i] += A[i][j];
        }
    }

    W = alloc_matrix(n, n); /* Building normalized matrix W */
    if (W == NULL) {
        free_matrix(A, n);
        free(degrees);
        return NULL;
    }
    for(i = 0; i < n; i++) {
        for(j = 0; j < n; j++) {
            /* Using Linear Algebra rules to speed up process */
            den = sqrt(degrees[i]) * sqrt(degrees[j]);
            W[i][j] = (den > 0.0) ? (A[i][j] / den) : 0.0;
        }
    }
    free_matrix(A, n);
    free(degrees);
    return W;
}





/* Compute denominator H * H^T * H (n x k). Returns NULL on error */
static double** compute_HHtH(double** H, int n, int k) {
    double** Ht = transpose(H, n, k);
    double** HtH = (Ht != NULL) ? mult_matrices(Ht, H, k, n, k) : NULL;
    double** HHtH = (HtH != NULL) ? mult_matrices(H, HtH, n, k, k) : NULL;
    free_matrix(Ht, k);
    free_matrix(HtH, k);
    return HHtH;
}


/* Apply update rule: H_new_ij = H_ij * (1 - beta + beta * WH_ij / HHtH_ij) */
static void apply_update_rule(double** H_new, double** H,
        double** WH, double** HHtH, int n, int k, double beta) {
    int i, j;
    for(i = 0; i < n; i++) {
        for(j = 0; j < k; j++) {
            H_new[i][j] = H[i][j] * (1.0 - beta +
                beta * (WH[i][j] / (HHtH[i][j] + 1e-6)));
        }
    }
}


/* Compute squared Frobenius norm of difference: ||A - B||_F^2 */
static double frob_norm_diff(double** A, double** B, int rows, int cols) {
    int i, j;
    double diff, result = 0.0;
    for(i = 0; i < rows; i++) {
        for(j = 0; j < cols; j++) {
            diff = A[i][j] - B[i][j];
            result += diff * diff;
        }
    }
    return result;
}

/*
 * SymNMF optimization of H.
 * Update rule:
 *   H_ij^(t+1) = H_ij^(t) * (1 - beta + beta * (W*H^(t))_ij
 *                / (H^(t)*(H^(t))^T*H^(t))_ij)
 * beta = 0.5, convergence: ||H^(t+1)-H^(t)||_F^2 < 1e-4, max 300 iter
 */
double** symnmf(double** H, double** W, int n, int k) {
    int iter;
    double beta = 0.5, fnorm;
    double** WH;
    double** HHtH;
    double** H_new;

    for(iter = 0; iter < 300; iter++) {
        WH = mult_matrices(W, H, n, n, k);
        HHtH = compute_HHtH(H, n, k);
        H_new = alloc_matrix(n, k);
        if (WH == NULL || HHtH == NULL || H_new == NULL) {
            free_matrix(WH, n);
            free_matrix(HHtH, n);
            free_matrix(H_new, n);
            free_matrix(H, n);
            return NULL;
        }
        apply_update_rule(H_new, H, WH, HHtH, n, k, beta);
        free_matrix(WH, n);
        free_matrix(HHtH, n);
        fnorm = frob_norm_diff(H_new, H, n, k);
        free_matrix(H, n);
        H = H_new;
        if (fnorm < 1e-4) break;
    }
    return H;
}



/* Compute the matrix requested by the given goal.
 * Return NULL if the goal is invalid or computation fails.
 */
static double** compute_goal(const char* goal, double** X, int n, int d) {
    if (strcmp(goal, "sym") == 0)
        return sym(X, n, d);
    if (strcmp(goal, "ddg") == 0)
        return ddg(X, n, d);
    if (strcmp(goal, "norm") == 0)
        return norm(X, n, d);
    return NULL;
}


/* Parse arguments, load the input file, run the requested goal,
 * print the result matrix, and return the process exit status.
 */
int main(int argc, char* argv[]) {
    char* goal;
    char* filename;
    int n, d;
    double** X;
    double** result;
    if (argc != 3) {
        printf("An Error Has Occurred\n");
        return 1;
    }
    goal = argv[1];
    filename = argv[2];
    X = read_data(filename, &n, &d);
    if (X == NULL) {
        printf("An Error Has Occurred\n");
        return 1;
    }
    result = compute_goal(goal, X, n, d);
    if (result == NULL) {
        printf("An Error Has Occurred\n");
        free_matrix(X, n);
        return 1;
    }
    print_matrix(result, n, n);
    free_matrix(result, n);
    free_matrix(X, n);
    return 0;
}