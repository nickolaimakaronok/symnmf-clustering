import sys
import numpy as np
import symnmfmodule as symnmf

np.random.seed(1234)


def read_data(filename):
    """Read data points from text file, return list of lists of floats"""
    data = []
    with open(filename, 'r') as f:
        for line in f:
            if not line.strip():        
                continue    
            row = [float(x) for x in line.strip().split(',')]
            data.append(row)
    return data


def print_matrix(matrix):
    """Print matrix with 4 decimal places, comma-separated, each row on new line"""
    for row in matrix:
        print(','.join('%.4f' % val for val in row))


def main():
    """Main entry point. Reads CMD args (k, goal, file_name), calls appropriate C function via symnmfmodule, prints result."""
    if len(sys.argv) != 4:
        print("An Error Has Occurred")
        sys.exit(1)
    try:
        k = int(sys.argv[1])
        goal = sys.argv[2]
        filename = sys.argv[3]
    except (IndexError, ValueError):
        print("An Error Has Occurred")
        sys.exit(1)
    X = read_data(filename)
    n = len(X)
    if k < 2 or k >= n:
        print("An Error Has Occurred")
        sys.exit(1)
    if goal == "sym":
        result = symnmf.sym(X)
    elif goal == "ddg":
        result = symnmf.ddg(X)
    elif goal == "norm":
        result = symnmf.norm(X)
    elif goal == "symnmf":
        W = symnmf.norm(X)
        m = np.mean(W)
        # Initialize H randomly from [0, 2*sqrt(m/k)] as described 
        H = np.random.uniform(0, 2 * np.sqrt(m / k), size=(n, k))
        result = symnmf.symnmf(H.tolist(), W)
    else:
        print("An Error Has Occurred")
        sys.exit(1)
    if result is None:
        print("An Error Has Occurred")
        sys.exit(1)
    print_matrix(result)



if __name__ == "__main__":
    try:
        main()
    except Exception:
        print("An Error Has Occurred")
        sys.exit(1)