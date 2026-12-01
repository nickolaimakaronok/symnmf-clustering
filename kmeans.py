import sys
import math

ERROR_MSG = "An Error Has Occurred"
EPS = 0.001


def compute_distance(point1, point2):
    """Compute Euclidean distance between two points"""
    sum_dist = 0
    for i in range(len(point1)):
        sum_dist += (point1[i] - point2[i]) ** 2
    return math.sqrt(sum_dist)


def initialize_centroids(data_points, k):
    """Take first k data points as initial centroids"""
    return [row[:] for row in data_points[:k]]


def update_all_clusters(centroids, data_points, k):
    """Assign each point to the nearest centroid"""
    clusters = [[] for _ in range(k)]
    for point in data_points:
        min_dist = compute_distance(centroids[0], point)
        min_idx = 0
        for j in range(1, k):
            dist = compute_distance(centroids[j], point)
            if dist < min_dist:
                min_dist = dist
                min_idx = j
        clusters[min_idx].append(point)
    return clusters


def update_centers(clusters, data_points, dim):
    """Compute new centroids as mean of each cluster"""
    centroids = []
    for cluster in clusters:
        size = len(cluster)
        if size == 0:
            centroids.append(data_points[0][:])
            continue
        centroid = [0.0] * dim
        for point in cluster:
            for i in range(dim):
                centroid[i] += point[i]
        for i in range(dim):
            centroid[i] /= size
        centroids.append(centroid)
    return centroids


def check_convergence(old, new, k, eps):
    """Check if all centroids moved less than eps"""
    for j in range(k):
        if compute_distance(old[j], new[j]) >= eps:
            return False
    return True


def read_input():
    """Read data points from stdin, comma-separated"""
    data_points = []
    try:
        for line in sys.stdin:
            if not line.strip():
                continue
            data_points.append([float(x) for x in line.split(',')])
    except Exception:
        print(ERROR_MSG)
        sys.exit(1)
    return data_points


def parse_args():
    """Parse and validate command line arguments, return (k, max_iter)"""
    if len(sys.argv) < 2 or len(sys.argv) > 3:
        print(ERROR_MSG)
        sys.exit(1)
    try:
        k = int(sys.argv[1])
        if k <= 0:
            print("Incorrect number of clusters!")
            sys.exit(1)
    except ValueError:
        print("Incorrect number of clusters!")
        sys.exit(1)
    max_iter = 400
    if len(sys.argv) == 3:
        try:
            max_iter = int(sys.argv[2])
            if not (1 < max_iter < 800):
                print("Incorrect maximum iteration!")
                sys.exit(1)
        except ValueError:
            print("Incorrect maximum iteration!")
            sys.exit(1)
    return k, max_iter


def run_kmeans(data_points, k, max_iter):
    """Run K-means algorithm, return final centroids"""
    dim = len(data_points[0])
    centroids = initialize_centroids(data_points, k)
    for _ in range(max_iter):
        clusters = update_all_clusters(centroids, data_points, k)
        new_centroids = update_centers(clusters, data_points, dim)
        if check_convergence(centroids, new_centroids, k, EPS):
            centroids = new_centroids
            break
        centroids = new_centroids
    return centroids

def main():
    """Main: parse args, read data, run kmeans, print results"""
    k, max_iter = parse_args()
    data_points = read_input()
    if len(data_points) == 0 or not (1 < k < len(data_points)):
        print(ERROR_MSG)
        sys.exit(1)
    centroids = run_kmeans(data_points, k, max_iter)
    for c in centroids:
        print(','.join('%.4f' % x for x in c))


if __name__ == "__main__":
    main()