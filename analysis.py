import sys
import numpy as np
from sklearn.metrics import silhouette_score
import symnmfmodule as symnmf
from kmeans import (compute_distance, update_all_clusters,
                    update_centers, initialize_centroids)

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


def symnmf_clustering(X, n, k):
    """
    Run full SymNMF algorithm and return cluster labels.
    Cluster assignment via argmax of each row of H (section 1.5)
    """
    W = symnmf.norm(X)
    m = np.mean(W)
    H = np.random.uniform(0, 2 * np.sqrt(m / k), size=(n, k))
    H = symnmf.symnmf(H.tolist(), W)
    return np.argmax(H, axis=1)


def kmeans_clustering(data_points, k):
    """
    Run K-means from HW1 and return cluster labels.
    Uses eps=1e-4, max_iter=300 as required in the document(section 2.9).
    """
    dim = len(data_points[0])
    centroids = initialize_centroids(data_points, k)

    for _ in range(300):
        clusters = update_all_clusters(centroids, data_points, k)
        new_centroids = update_centers(clusters, data_points, dim)
        converged = all(
            compute_distance(centroids[j], new_centroids[j]) < 1e-4
            for j in range(k)
        )
        centroids = new_centroids
        if converged:
            break
    
    # Assign final labels: each point gets closest centroid
    labels = []
    for point in data_points:
        dists = [compute_distance(point, c) for c in centroids]
        labels.append(dists.index(min(dists)))
    return labels


def main():
    """
    Compare SymNMF and K-means clustering using silhouette score.
    Args: k (number of clusters), file_name (path to input .txt).
    """
    k = int(sys.argv[1])
    filename = sys.argv[2]

    X = read_data(filename)
    X_np = np.array(X)

    nmf_labels = symnmf_clustering(X, len(X), k)
    kmeans_labels = kmeans_clustering(X, k)

    print("nmf: %.4f" % silhouette_score(X_np, nmf_labels))
    print("kmeans: %.4f" % silhouette_score(X_np, kmeans_labels))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        print("An Error Has Occurred")
        sys.exit(1)
