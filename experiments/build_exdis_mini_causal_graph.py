from algorithms.final_algorithm.full import acs, meps, so
import networkx as nx
from networkx.drawing.nx_pydot import write_dot


def remove_nodes(G, nodes_to_remove):
    G_pruned = G.copy()
    G_pruned.remove_nodes_from(nodes_to_remove)
    return G_pruned

#['so', ['YearsCodingProf', 'Hobby', 'ConvertedSalary', 'Gender', 'Age', 'EducationParents', 'RaceEthnicity_WhiteorofEuropeandescent', 'Country']]]:
                      # ['acs', ['TotalPersonEarnings', 'EducationalAttainment', 'MaritalStatus', 'WithADisability', 'Sex', 'HealthInsuranceCoverageRecode']]:
    # meps = Dataset(name="meps", outcome_col="FeltNervous",
    #                treatments=['Exercise', 'CurrentlySmoke', 'HoldHealthInsurance', 'Student', 'IsWorking',
    #                            'LongSinceLastFluVaccination', 'WearsSeatBelt', 'TakesAspirinFrequently'],
    #                subpopulations=['MaritalStatus', 'Region', 'Race', 'Age', 'IsDiagnosedDiabetes',
    #                                'IsDiagnosedAsthma', 'IsBornInUSA', 'DoesDoctorRecommendExercise'],
dicty = {'acs': [['MaritalStatus', 'WithADisability', 'Sex'], ['TotalPersonEarnings', 'EducationalAttainment'], 'HealthInsuranceCoverageRecode'],
         'so': [['Gender', 'Age', 'EducationParents', 'RaceEthnicity_WhiteorofEuropeandescent', 'Country'], ['YearsCodingProf', 'Hobby'], 'ConvertedSalary'],
         'meps': [['MaritalStatus', 'Region', 'Race', 'Age', 'IsDiagnosedDiabetes', 'IsDiagnosedAsthma', 'IsBornInUSA', 'DoesDoctorRecommendExercise'],
                  ['Exercise', 'CurrentlySmoke', 'HoldHealthInsurance', 'Student', 'IsWorking', 'LongSinceLastFluVaccination', 'WearsSeatBelt', 'TakesAspirinFrequently'], 'FeltNervous']}

for dataset, value in dicty.items():
    l1, l2, outcome = value
    for n in l2:
        l1.append(n)
    l1.append(outcome)
    base_graph = nx.DiGraph(nx.nx_pydot.read_dot(f"data/{dataset}/causal_graph.dot"))
    removes_nodes = [x for x in list(base_graph.nodes) if x not in l1]
    G = remove_nodes(base_graph, removes_nodes)
    write_dot(G, f"outputs/dags/causal_graph_exdis_mini_{dataset}.dot")

