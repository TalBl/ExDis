import pandas as pd

# Step 1: Load data
methods = ["default", "integration", "fci", "ges"]
method_names = {"default": "DEFAULT", "integration": "INTEGRATION", "fci": "FCI", "ges": "GES"}

results = {}
for method in methods:
    df = pd.read_csv(f"outputs/dags/{method}_results.csv")
    df = df.set_index("dataset")["res"]
    results[method_names[method]] = df

# Step 2: Normalize all methods by 'INTEGRATION'
normalized_scores = pd.DataFrame()
for method in method_names.values():
    normalized_scores[method] = results[method] / results["INTEGRATION"]

datasets = results["INTEGRATION"].index.tolist()

# Step 3: Output LaTeX pgfplots code
print(r"""\begin{tikzpicture}
\begin{axis}[
    ybar,
    bar width=0.25cm,
    width=12cm,
    height=6cm,
    enlarge x limits=0.15,
    ylabel={Normalized Score (vs. Integration)},
    symbolic x coords={""" + ",".join(datasets) + r"""},
    xtick=data,
    x tick label style={rotate=45, anchor=east},
    legend style={at={(0.5,1.1)}, anchor=south, legend columns=2},
    ymin=0,
    ymax=1.2,
    nodes near coords,
    nodes near coords align={vertical}
]
""")

for method in method_names.values():
    print(r"\addplot+[ybar] coordinates {")
    for dataset in datasets:
        score = normalized_scores.loc[dataset, method]
        print(f"({dataset}, {score:.3f})")
    print("};")
    print(f"\\addlegendentry{{{method}}}")

print(r"""\end{axis}
\end{tikzpicture}""")
