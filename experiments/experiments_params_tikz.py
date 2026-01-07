import pandas as pd
def tikz_scatter_from_df(df):
    datasets = df['dataset'].unique()
    thresholds = df['jaccard_threshold'].unique()

    # Assign colors and markers
    colors = ['blue', 'red', 'green', 'orange', 'purple', 'black']
    markers = ['*', 'square*', 'triangle*', 'diamond*', 'o']

    dataset_color = {ds: colors[i % len(colors)] for i, ds in enumerate(datasets)}
    threshold_marker = {th: markers[i % len(markers)] for i, th in enumerate(thresholds)}

    print(r"\begin{tikzpicture}")
    print(r"\begin{axis}[")
    print(r"    width=12cm,")
    print(r"    height=7cm,")
    print(r"    xlabel={$k$},")
    print(r"    ylabel={Normalized Score},")
    print(r"    legend style={at={(0.5,1.1)}, anchor=south, legend columns=3},")
    print(r"    grid=major,")
    print(r"    mark options={scale=1.3},")
    print(r"]")

    # Group by dataset and threshold
    for (ds, th), group in df.groupby(['dataset', 'jaccard_threshold']):
        color = dataset_color[ds]
        marker = threshold_marker[th]
        print(rf"\addplot+[only marks, color={color}, mark={marker}] coordinates {{")
        for _, row in group.iterrows():
            print(f"({row['k']}, {row['norm_score']})")
        print("};")
        print(rf"\addlegendentry{{{ds}, {th}}}")

    print(r"\end{axis}")
    print(r"\end{tikzpicture}")

tikz_scatter_from_df(pd.read_csv("outputs/parameters/k_results.csv"))