import numpy as np
import pandas as pd
import ast
from scipy.cluster.hierarchy import linkage, fcluster
from scipy.spatial.distance import squareform

from Utils import Dataset, get_indices, calc_sim


def subpop_distance(s1, s2):
    d1 = set(ast.literal_eval(s1).items())
    d2 = set(ast.literal_eval(s2).items())
    return len(d1.symmetric_difference(d2))

def cluster_subpops_by_definition(df, num_clusters):
    subpops = df['subpop'].tolist()
    n = len(subpops)

    # Compute full distance matrix
    dist_matrix = np.zeros((n, n))
    for i in range(n):
        for j in range(i + 1, n):
            dist = subpop_distance(subpops[i], subpops[j])
            dist_matrix[i, j] = dist_matrix[j, i] = dist

    condensed = squareform(dist_matrix)
    Z = linkage(condensed, method='average')
    labels = fcluster(Z, num_clusters, criterion='maxclust')
    df['cluster'] = labels
    return df

def greedy_select_diverse_top_k(df, k, jaccard_threshold, data):
    """
    Selects top-k diverse explanations using greedy selection.
    Constraints:
      - High score
      - Jaccard distance ≥ threshold between any pair
      - Each from a different cluster
    Optimized with caching.
    """
    selected = []
    used_clusters = set()
    df_sorted = df.sort_values('score', ascending=False).reset_index(drop=True)

    # Precompute indices as sets and store in a list for reuse
    indices_list = [set(row['indices']) for _, row in df_sorted.iterrows()]
    cluster_list = df_sorted['cluster'].tolist()
    jaccard_cache = {}

    for i, row in df_sorted.iterrows():
        if cluster_list[i] in used_clusters:
            continue

        candidate_indices = indices_list[i]
        is_far_enough = True

        for j, sel in enumerate(selected):
            pair_key = tuple(sorted((i, sel['row_index'])))
            if pair_key in jaccard_cache:
                jaccard_dist = jaccard_cache[pair_key]
            else:
                sel_indices = indices_list[sel['row_index']]
                jaccard_dist = calc_sim(candidate_indices, sel_indices)
                jaccard_cache[pair_key] = jaccard_dist

            if jaccard_dist > jaccard_threshold:
                is_far_enough = False
                break

        if is_far_enough:
            selected.append({'row_index': i, 'row': row})
            used_clusters.add(cluster_list[i])

        if len(selected) == k:
            break

    return pd.DataFrame([sel['row'] for sel in selected])



def clustering(d: Dataset, k: int, jaccard_threshold: float, num_clusters: int):
    df_candidates = pd.read_csv(f"outputs/{d.name}/subpopulations_and_treatments.csv")
    data = pd.read_csv(f"outputs/{d.name}/clean_data.csv")
    df_candidates['indices'] = df_candidates['subpop'].apply(get_indices, data=data)
    df = cluster_subpops_by_definition(df_candidates, num_clusters=num_clusters)
    final_df = greedy_select_diverse_top_k(df, k=k, jaccard_threshold=jaccard_threshold, data=data)
    return final_df