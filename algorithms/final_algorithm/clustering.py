import os

import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import linkage, dendrogram, fcluster
from sklearn.metrics import silhouette_score
import matplotlib.pyplot as plt
import ast


def compute_jaccard_distance_matrix(subpop_indices_list):
    n = len(subpop_indices_list)
    dist_matrix = np.zeros((n, n))

    for i in range(n):
        for j in range(i + 1, n):
            A = subpop_indices_list[i]
            B = subpop_indices_list[j]
            intersection = len(A & B)
            union = len(A | B)
            sim = intersection / union if union > 0 else 0
            dist = 1 - sim
            dist_matrix[i, j] = dist
            dist_matrix[j, i] = dist

    return dist_matrix


def cluster_overlap_analysis(d, dist_matrix, max_clusters=20):
    # Linkage matrix
    Z = linkage(dist_matrix, method='average')

    # Plot dendrogram
    plt.figure(figsize=(12, 6))
    dendrogram(Z)
    plt.title("Dendrogram of Subpopulation Overlap Clustering")
    plt.xlabel("Subpopulations")
    plt.ylabel("Jaccard Distance")
    plt.show()

    # Test different cluster counts
    intra_means = []
    inter_means = []
    silhouettes = []
    cluster_counts = list(range(2, max_clusters + 1))

    for n_clusters in cluster_counts:
        labels = fcluster(Z, n_clusters, criterion='maxclust')

        intra_dists = []
        inter_dists = []

        for i in range(len(dist_matrix)):
            for j in range(i + 1, len(dist_matrix)):
                if labels[i] == labels[j]:
                    intra_dists.append(dist_matrix[i, j])
                else:
                    inter_dists.append(dist_matrix[i, j])

        if intra_dists:
            intra_means.append(np.mean(intra_dists))
        else:
            intra_means.append(0)
        if inter_dists:
            inter_means.append(np.mean(inter_dists))
        else:
            inter_means.append(0)

        # Silhouette score
        if len(set(labels)) > 1:
            silhouettes.append(silhouette_score(dist_matrix, labels, metric='precomputed'))
        else:
            silhouettes.append(0)

    # Plot intra/inter distance
    plt.figure(figsize=(10, 5))
    plt.plot(cluster_counts, intra_means, marker='o', label='Intra-cluster mean distance')
    plt.plot(cluster_counts, inter_means, marker='o', label='Inter-cluster mean distance')
    plt.xlabel("Number of clusters")
    plt.ylabel("Distance")
    plt.legend()
    plt.title("Intra vs Inter cluster distances")
    plt.savefig(f"results1_{d.name}.jpg")

    # Plot silhouette
    plt.figure(figsize=(10, 5))
    plt.plot(cluster_counts, silhouettes, marker='o')
    plt.xlabel("Number of clusters")
    plt.ylabel("Silhouette score")
    plt.title("Silhouette scores for different cluster counts")
    plt.savefig(f"results2_{d.name}.jpg")

    return {
        "cluster_counts": cluster_counts,
        "intra_means": intra_means,
        "inter_means": inter_means,
        "silhouettes": silhouettes
    }




# Example usage:
# Suppose final_df is your dataframe with a column 'indices' (sets of row indices)
# def run_cluster_pipeline(max_clusters=20):
#     for d in [meps, so, acs]:
#         d1 = pd.read_csv(f"outputs/{d.name}/subpopulations_and_treatments.csv")[['subpop']]
#         d2 = pd.read_csv(f"outputs/{d.name}/lattice_search.csv")[['subpop']]
#         final_df = pd.concat([d1, d2])
#         data = pd.read_csv(f"outputs/{d.name}/clean_data.csv")
#         final_df['indices'] = final_df['subpop'].apply(get_indices, data=data)
#         subpop_indices_list = final_df['indices'].tolist()
#         dist_matrix = compute_jaccard_distance_matrix(subpop_indices_list)
#         results = cluster_overlap_analysis(d, dist_matrix, max_clusters=max_clusters)

# run_cluster_pipeline()

import pandas as pd

def select_top_explanations(d, k=5, threshold=0.25):
    """
    Select top k explanations, one from each cluster (highest score in cluster).
    Assumes df has 'score' column.
    """
    d1 = pd.read_csv(f"outputs/{d.name}/subpopulations_and_treatments.csv")
    # d2 = pd.read_csv(f"outputs/{d.name}/lattice_search.csv").drop(['itemset_index'], axis=1)
    # final_df = pd.concat([d1, d2])
    final_df = d1
    data = pd.read_csv(f"outputs/{d.name}/clean_data.csv")
    final_df['indices'] = final_df['subpop'].apply(get_indices, data=data)
    subpop_indices_list = final_df['indices'].tolist()
    dist_matrix = compute_jaccard_distance_matrix(subpop_indices_list)
    Z = linkage(dist_matrix, method='average')
    labels = fcluster(Z, 2*k, criterion='maxclust')
    final_df['cluster'] = labels
    final_df[['subpop', 'treatment_combo', 'cluster']].to_csv(f"outputs/{d.name}/clustering_labels.csv", index=False)

    # Sort each cluster by score descending
    top_in_clusters = final_df.sort_values('score', ascending=False).groupby('cluster').head(1)

    # Sort the top explanations themselves
    top_in_clusters = top_in_clusters.sort_values('score', ascending=False)

    # Pick up to k
    selected = top_in_clusters.head(k)

    # Check Jaccard distance between selected
    selected_indices = selected['indices'].tolist()
    n = len(selected_indices)
    violations = []
    for i in range(n):
        for j in range(i + 1, n):
            A = selected_indices[i]
            B = selected_indices[j]
            intersection = len(A & B)
            union = len(A | B)
            sim = intersection / union if union > 0 else 0
            dist = 1 - sim
            if dist > threshold:
                violations.append((i, j, dist))

    if violations:
        print(f"⚠ Distance violations found in selected top {k} explanations (threshold {threshold}):")
        for i, j, dist in violations:
            print(f"  Pair ({i}, {j}): Jaccard distance = {dist:.3f}")
    else:
        print(f"✅ All selected pairs have Jaccard distance ≤ {threshold}")

    return selected


# Assume final_df = your DataFrame with scores and indices
# labels = fcluster(Z, 10, criterion='maxclust')
# from time import time
# for d in [meps, so, acs]:
#     start = time()
#     selected_df = select_top_explanations(d, k=5)
#     selected_df[['subpop', 'treatment_combo', 'ate1', 'ate2', 'score', 'cluster']].to_csv(f"outputs/{d.name}/clustering_results.csv", index=False)
#     end = time()
#     print(f"{d.name} took {end - start} seconds")
