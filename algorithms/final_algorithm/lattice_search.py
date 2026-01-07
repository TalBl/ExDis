import ast
import itertools
from tqdm import tqdm
import networkx as nx
from time import time
import numpy as np
import pandas as pd
from collections import Counter

from collections import defaultdict
from algorithms.final_algorithm.find_best_treatment import modify_graph_on_demand, prune_graph, load_valid_treatments
from Utils import getTreatmentATE, Dataset

def filter_leaf_subpops(df):
    """
    From initial_df, find subpop rows that correspond to leaf subpopulations
    in the inclusion tree (where leaf = no child differing by exactly 1 condition).
    """
    # Parse subpops once, keep original row index for mapping back
    subpop_map = {
        idx: frozenset(ast.literal_eval(subpop).items())
        for idx, subpop in df['subpop'].items()
    }
    subpop_sets = list(subpop_map.values())

    # Build tree
    tree = defaultdict(list)
    for parent in subpop_sets:
        for child in subpop_sets:
            if parent < child and len(child) == len(parent) + 1:
                tree[parent].append(child)

    all_parents = set(tree.keys())
    leaf_subpops = {s for s in subpop_sets if s not in all_parents}

    # Filter df where subpop set is in leaves
    leaf_idx = [idx for idx, s in subpop_map.items() if s in leaf_subpops]
    return df.loc[leaf_idx].copy()


def parse_conditions(subpop_str, treatment_str):
    subpop = ast.literal_eval(subpop_str)
    treatment = ast.literal_eval(treatment_str)
    return subpop, treatment

def generate_generalizations(subpop):
    conditions = list(subpop.items())
    generalizations = []
    for r in range(1, len(conditions)):
        for subset in itertools.combinations(conditions, r):
            generalizations.append(dict(subset))
    return generalizations

def generate_refinements(subpop, good_conditions):
    refinements = []
    for cond in good_conditions:
        if cond not in subpop.items():
            new_subpop = subpop.copy()
            new_subpop[cond[0]] = cond[1]
            refinements.append([new_subpop, cond])
    return refinements

def build_filter_cache(data, universe_conditions):
    filter_cache = {}
    for attr, val in universe_conditions:
        filter_cache[(attr, val)] = set(data[data[attr] == val].index)
    filter_cache[("group1", 1)] = set(data[data["group1"] == 1].index)
    filter_cache[("group2", 1)] = set(data[data["group2"] == 1].index)
    return filter_cache

def refine_indices(parent_idx, attr, val, filter_cache):
    return parent_idx & filter_cache[(attr, val)]

def is_redundant(subset, selected_groups, overlap_thresh=0.9):
    subset_idx = set(subset.index)
    for group in selected_groups:
        if 'indices' not in group:
            continue
        overlap = len(subset_idx & group['indices']) / len(group['indices'])
        if overlap >= overlap_thresh:
            return True
    return False

def parse_initial_df(initial_df, data, cache):
    initial_candidates = []

    for _, row in initial_df.iterrows():
        subpop = ast.literal_eval(row['subpop'])

        # Build initial index set
        idx = set(data.index)
        for attr, val in subpop.items():
            idx = refine_indices(idx, attr, val, cache)

        initial_candidates.append({
            'subpop': row['subpop'],
            'treatment_combo': row['treatment_combo'],
            'utility': row['score'] * np.log(len(idx)) / (1 + len(subpop)),
            'score': row['score'],
            'ate1': row['ate1'],
            'p-value1': row['p-value1'],
            'ate2': row['ate2'],
            'p-value2': row['p-value2'],
            'size': len(idx),
            'indices': idx
        })
    return initial_candidates


def smart_lattice_search(d: Dataset, beam_width=20, max_iter=5, min_size=30, max_outcome=1):
    initial_df = pd.read_csv(f"outputs/{d.name}/subpopulations_and_treatments.csv")
    data = pd.read_csv(f"outputs/{d.name}/clean_data.csv")
    initial_df['score'] = (initial_df['ate1'] - initial_df['ate2']).abs()
    min_score = initial_df['score'].min()
    score_thresh = 0.1 * min_score
    seen_subpops, universe_conditions = set(), set()
    treat_heatmap = Counter()
    treat_heatmap.update(initial_df['treatment_combo'])
    valid_treatments = [ast.literal_eval(cond) for cond, _ in treat_heatmap.most_common(10)]
    checks = 0

    # Build initial good conditions universe
    for row in initial_df['subpop']:
        subpop = ast.literal_eval(row)
        seen_subpops.add(str(dict(sorted(subpop.items()))))
        universe_conditions.update(subpop.items())

    selected_groups = []
    current_seeds = filter_leaf_subpops(initial_df)
    attr_heatmap = Counter()
    deep_search_mode = False

    for it in range(max_iter):
        print(f"Iteration {it + 1}")
        candidates, good_conditions = [] , []

        # Build heatmap of good attributes
        for idx, row in current_seeds.iterrows():
            subpop = ast.literal_eval(row['subpop'])
            score = abs(row['ate1'] - row['ate2'])
            if (score >= score_thresh) and (row['p-value1'] < 0.05) and (row['p-value2'] < 0.05) and (d.func_filter_treats(row['ate1'], row['ate2'])):
                good_conditions.extend(subpop.items())
        if not good_conditions:
            if not deep_search_mode:
                print(
                    "No promising conditions found at this level. Entering deep search mode with full universe conditions.")
                good_conditions = list(universe_conditions)
                deep_search_mode = True
                continue  # go another round of expansions with this fallback
            else:
                print("Deep search already attempted. Stopping.")
                break
        attr_heatmap.update(good_conditions)
        # Prioritize good conditions for refinements
        good_conds_sorted = [cond for cond, _ in attr_heatmap.most_common(10)] or list(universe_conditions)
        filter_cache = build_filter_cache(data, universe_conditions)
        comparison_groups = parse_initial_df(initial_df, data, filter_cache)

        # Expand
        for idx, row in tqdm(current_seeds.iterrows(), total=len(current_seeds)):
            subpop, treatment = parse_conditions(row['subpop'], row['treatment_combo'])
            gens = generate_generalizations(subpop)
            gens.append(subpop)
            parent_idx = set(data.index)
            for attr, val in subpop.items():
                parent_idx = refine_indices(parent_idx, attr, val, filter_cache)

            for g in gens:
                g_idx = parent_idx
                if g != subpop:
                    g_idx = set(data.index)
                    for attr, val in g.items():
                        g_idx = refine_indices(g_idx, attr, val, filter_cache)
                refs = generate_refinements(g, good_conds_sorted)
                for r, cond in refs:
                    checks += 1
                    ordered_str = str(dict(sorted(r.items())))
                    if ordered_str in seen_subpops:
                        continue  # skip duplicate
                    seen_subpops.add(ordered_str)
                    r_idx = refine_indices(g_idx, cond[0], cond[1], filter_cache)
                    if len(r_idx) < min_size:
                        continue
                    r_data = data.loc[list(r_idx)]
                    if is_redundant(r_data, comparison_groups):
                        continue
                    df_group1 = r_data.loc[list(refine_indices(r_idx, "group1", 1, filter_cache))]
                    df_group2 = r_data.loc[list(refine_indices(r_idx, "group2", 1, filter_cache))]
                    if not d.func_filter_subs(df_group1[d.outcome_col].mean(), df_group2[d.outcome_col].mean()):
                        continue

                    treatment_results = []
                    for treatment in valid_treatments:
                        if len(treatment) == 1:
                            causal_graph = f"data/{d.name}/causal_dags_files/graph_{treatment[0][0]}.dot"
                        else:
                            base_graph = nx.DiGraph(nx.nx_pydot.read_dot(d.dag_file))
                            causal_graph = modify_graph_on_demand(base_graph, treatment)
                            causal_graph = prune_graph(causal_graph, "TempTreatment", d.outcome_col)
                        res1 = getTreatmentATE(df_group1, causal_graph, treatment, d.outcome_col)
                        if res1:
                            res2 = getTreatmentATE(df_group2, causal_graph, treatment, d.outcome_col)
                        else:
                            continue
                        if not res2:
                            continue
                        result = {'ate1': res1[0], 'ate2': res2[0], 'pval1': res1[1], 'pval2': res2[1]}
                        if result['pval1'] >= 0.05 or result['pval2'] >= 0.05 or not d.func_filter_treats(result['ate1'], result['ate2']):
                            continue
                        score = abs(result['ate1'] - result['ate2']) / max_outcome
                        treatment_results.append({
                            'treatment_combo': str(treatment),
                            'score': score,
                            'ate1': result['ate1'],
                            'pval1': result['pval1'],
                            'ate2': result['ate2'],
                            'pval2': result['pval2'],
                        })

                    if treatment_results:
                        best = max(treatment_results, key=lambda x: x['score'])
                        utility = best['score'] * np.log(len(r_idx)) / (1 + len(r))

                        candidates.append({
                            'subpop': str(r),
                            'treatment_combo': str(best['treatment_combo']),
                            'utility': utility,
                            'score': best['score'],
                            'ate1': best['ate1'],
                            'p-value1': best['pval1'],
                            'ate2': best['ate2'],
                            'p-value2': best['pval2'],
                            'size': len(r_idx),
                            'indices': set(r_idx)  # for redundancy check
                        })

        if not candidates:
            print("No candidates found this round. Stopping.")
            break

        # Select beam
        candidates = sorted(candidates, key=lambda x: x['score'], reverse=True)
        top_candidates = candidates[:beam_width]

        # Update selected and seeds
        selected_groups.extend(top_candidates)
        comparison_groups.extend(top_candidates)
        current_seeds = pd.DataFrame(top_candidates)
    print(f"total {checks} checks for {d.name}")
    print(f"total {len(seen_subpops)} subpops for {d.name}")
    return pd.DataFrame(selected_groups)

import pandas as pd
import ast

# Example data
df_subpop = pd.DataFrame({
    'subpop': [
        "{'WithADisability': 'no', 'Age': '30-40'}",
        "{'Age': '50-60', 'WithADisability': 'yes'}"
    ]
})

df_itemset = pd.DataFrame({
    'itemset': [
        "frozenset({'Age=30-40', 'WithADisability=no'})",
        "frozenset({'WithADisability=yes', 'Age=50-60'})"
    ]
})

# Convert subpop string to normalized frozenset of key=value
def subpop_to_normalized_set(subpop_str):
    d = ast.literal_eval(subpop_str)
    items = [f"{k}={v}" for k, v in d.items()]
    return frozenset(sorted(items))

# Convert itemset string to normalized frozenset
def itemset_str_to_normalized_set(itemset_str):
    inner = itemset_str.replace('frozenset(', '').rstrip(')').strip()
    # Convert to set, sort for consistency
    s = ast.literal_eval(inner)
    return frozenset(sorted(s))


def call_lattice_search(d: Dataset, max_outcome):
    final_groups = smart_lattice_search(
        d=d,
        beam_width=20,
        max_iter=5,
        min_size=30,
        max_outcome=max_outcome
    )
    if len(final_groups) == 0:
        pd.DataFrame(columns=[
            'subpop', 'treatment_combo', 'score',
            'ate1', 'p-value1', 'ate2', 'p-value2', 'size', 'itemset_index'
        ]).to_csv(f"outputs/{d.name}/lattice_search.csv", index=False)
    else:
        df_itemset = pd.read_csv(f"outputs/{d.name}/interesting_subpopulations_full.csv")[['itemset']]
        # Apply conversions
        final_groups['norm_set'] = final_groups['subpop'].apply(subpop_to_normalized_set)
        df_itemset['norm_set'] = df_itemset['itemset'].apply(itemset_str_to_normalized_set)

        # Build mapping from normalized set to index
        itemset_map = {v: idx for idx, v in df_itemset['norm_set'].items()}

        # Map subpop normalized set to itemset index
        final_groups['itemset_index'] = final_groups['norm_set'].map(itemset_map)

        # Final result
        final_groups.drop(['indices', 'norm_set'], axis=1).to_csv(f"outputs/{d.name}/lattice_search.csv", index=False)
