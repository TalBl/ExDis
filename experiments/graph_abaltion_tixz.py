import pandas as pd

def print_runtime_graph_tikz(df):
    df["dataset"] = df["dataset"].astype(str)
    df["method"] = df["method"].astype(str)

    datasets = df["dataset"].unique().tolist()
    methods = df["method"].unique().tolist()

    # TikZ hatch patterns
    hatch_patterns = ['north east lines', 'north west lines', 'crosshatch', 'horizontal lines', 'vertical lines']
    method_to_pattern = {method: hatch_patterns[i % len(hatch_patterns)] for i, method in enumerate(methods)}

    # Pivot the data
    pivot = df.pivot(index="dataset", columns="method", values="runtime")

    # Begin TikZ code
    print(r"\begin{tikzpicture}")
    print(r"\begin{axis}[")
    print(r"    ybar,")
    print(r"    bar width=0.25cm,")
    print(r"    width=12cm,")
    print(r"    height=6cm,")
    print(r"    enlarge x limits=0.15,")
    print(r"    ylabel={Runtime (seconds)},")
    print(r"    symbolic x coords={" + ", ".join(datasets) + "},")
    print(r"    xtick=data,")
    print(r"    x tick label style={rotate=45, anchor=east},")
    print(r"    legend style={at={(0.5,1.1)}, anchor=south, legend columns=2},")
    print(r"    ymin=0,")
    print(f"    ymax={df['runtime'].max() * 1.1:.1f},")
    print(r"    nodes near coords,")
    print(r"    nodes near coords align={vertical},")
    print(r"    pattern color=black,")
    print(r"]")

    for method in methods:
        print(f"\\addplot+[pattern={method_to_pattern[method]}] coordinates {{")
        for dataset in datasets:
            val = pivot.loc[dataset, method]
            print(f"({dataset}, {val:.1f})")
        print("};")
        print(f"\\addlegendentry{{{method}}}")

    print(r"\end{axis}")
    print(r"\end{tikzpicture}")


print_runtime_graph_tikz(pd.read_csv("outputs/optimizations/results.csv"))