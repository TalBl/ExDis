"""
Mock data for MEPS dataset demo.
This provides pre-computed explanations for the video demo.

MEPS: Medical Expenditure Panel Survey
Outcome: FeltNervous (probability of feeling nervous)
Group A: Male (group1=1)
Group B: Non-Male (group1=0)
"""

MEPS_EXPLANATIONS = [
    {
        "id": "exp_0",
        "rank": 1,
        "explanation_text": "For young White individuals under 30 who were never married and whose doctor did not recommend exercise, feeling nervous is more influenced by not exercising for males compared to non-males.",
        "subpopulation_str": "young White individuals under 30 who were never married and whose doctor did not recommend exercise",
        "treatment_str": "not exercising regularly",
        "conditions": [
            {"attribute": "Age", "operator": "=", "value": "<30.00"},
            {"attribute": "Race", "operator": "=", "value": "White"},
            {"attribute": "DoesDoctorRecommendExercise", "operator": "=", "value": 0.0},
            {"attribute": "MaritalStatus", "operator": "=", "value": "NeverMarried"},
        ],
        "treatments": [
            {"attribute": "Exercise", "value": "0.0"}
        ],
        "avg1": 28.5,  # 28.5% of males felt nervous
        "avg2": 17.6,  # 17.6% of non-males felt nervous
        "ate1": 28.53,
        "ate2": 17.63,
        "score": 0.1090,
        "support": 0.08,
        "subpopulation_size": 890,
    },
    {
        "id": "exp_1",
        "rank": 2,
        "explanation_text": "For divorced White individuals born in the USA without diabetes, feeling nervous is more influenced by not smoking for males compared to non-males.",
        "subpopulation_str": "divorced White individuals born in the USA without diabetes",
        "treatment_str": "not currently smoking",
        "conditions": [
            {"attribute": "IsDiagnosedDiabetes", "operator": "=", "value": 0.0},
            {"attribute": "MaritalStatus", "operator": "=", "value": "Divorced"},
            {"attribute": "IsBornInUSA", "operator": "=", "value": 1.0},
            {"attribute": "Race", "operator": "=", "value": "White"},
        ],
        "treatments": [
            {"attribute": "CurrentlySmoke", "value": "0"}
        ],
        "avg1": 18.1,
        "avg2": 10.3,
        "ate1": 18.12,
        "ate2": 10.32,
        "score": 0.0780,
        "support": 0.06,
        "subpopulation_size": 670,
    },
    {
        "id": "exp_2",
        "rank": 3,
        "explanation_text": "For individuals aged 30-42 born in the USA without diabetes, feeling nervous is more influenced by not smoking for males compared to non-males.",
        "subpopulation_str": "individuals aged 30-42 born in the USA without diabetes",
        "treatment_str": "not currently smoking",
        "conditions": [
            {"attribute": "Age", "operator": "=", "value": "30.00-42.00"},
            {"attribute": "IsDiagnosedDiabetes", "operator": "=", "value": 0.0},
            {"attribute": "IsBornInUSA", "operator": "=", "value": 1.0},
        ],
        "treatments": [
            {"attribute": "CurrentlySmoke", "value": "0"}
        ],
        "avg1": 15.5,
        "avg2": 8.6,
        "ate1": 15.54,
        "ate2": 8.62,
        "score": 0.0692,
        "support": 0.12,
        "subpopulation_size": 1340,
    },
    {
        "id": "exp_3",
        "rank": 4,
        "explanation_text": "For never-married individuals aged 30-42 without diabetes, feeling nervous is more influenced by not exercising for males compared to non-males.",
        "subpopulation_str": "never-married individuals aged 30-42 without diabetes",
        "treatment_str": "not exercising regularly",
        "conditions": [
            {"attribute": "MaritalStatus", "operator": "=", "value": "NeverMarried"},
            {"attribute": "Age", "operator": "=", "value": "30.00-42.00"},
            {"attribute": "IsDiagnosedDiabetes", "operator": "=", "value": 0.0},
        ],
        "treatments": [
            {"attribute": "Exercise", "value": "0.0"}
        ],
        "avg1": 16.5,
        "avg2": 11.5,
        "ate1": 16.51,
        "ate2": 11.46,
        "score": 0.0505,
        "support": 0.09,
        "subpopulation_size": 1010,
    },
    {
        "id": "exp_4",
        "rank": 5,
        "explanation_text": "For White individuals in the West region, born in the USA, without diabetes, whose doctor recommends exercise, feeling nervous is more influenced by not exercising for males compared to non-males.",
        "subpopulation_str": "White individuals in the West region, born in the USA, without diabetes, whose doctor recommends exercise",
        "treatment_str": "not exercising regularly",
        "conditions": [
            {"attribute": "Region", "operator": "=", "value": "West"},
            {"attribute": "IsBornInUSA", "operator": "=", "value": 1.0},
            {"attribute": "IsDiagnosedDiabetes", "operator": "=", "value": 0.0},
            {"attribute": "DoesDoctorRecommendExercise", "operator": "=", "value": 1.0},
            {"attribute": "Race", "operator": "=", "value": "White"},
        ],
        "treatments": [
            {"attribute": "Exercise", "value": "0.0"}
        ],
        "avg1": 14.5,
        "avg2": 10.3,
        "ate1": 14.54,
        "ate2": 10.30,
        "score": 0.0424,
        "support": 0.05,
        "subpopulation_size": 560,
    },
]

# Global averages for MEPS dataset (values are percentages, e.g., 0.142 = 14.2%)
MEPS_GLOBAL_STATS = {
    "global_group_a": 14.2,  # Males average FeltNervous rate (%)
    "global_group_b": 9.8,   # Non-Males average FeltNervous rate (%)
    "global_disparity": 4.4, # Difference in percentage points
    "total_rows": 11210,
    "outcome_type": "percentage",  # Display as percentage with %
    "outcome_unit": "%",
}

# Available values for editing conditions (for the demo)
MEPS_ATTRIBUTE_VALUES = {
    "Age": ["<30.00", "30.00-42.00", "42.00-54.00", "54.00-66.00", ">66.00"],
    "Race": ["White", "Black", "Hispanic", "Asian/Hawaiian/PacificIls", "Other"],
    "MaritalStatus": ["Married", "NeverMarried", "Divorced", "Widowed", "Separated"],
    "Region": ["Northeast", "Midwest", "South", "West"],
    "IsBornInUSA": [0.0, 1.0],
    "IsDiagnosedDiabetes": [0.0, 1.0],
    "IsDiagnosedAsthma": [0.0, 1.0],
    "DoesDoctorRecommendExercise": [0.0, 1.0],
}

# Jaccard similarity matrix for explanations (from outputs/meps/jaccard_matrix.csv)
# Shows how similar each pair of explanations is (lower = more diverse)
MEPS_JACCARD_MATRIX = [
    [1.0000, 0.0000, 0.0000, 0.0000, 0.0000],
    [0.0000, 1.0000, 0.0497, 0.0000, 0.0673],
    [0.0000, 0.0497, 1.0000, 0.2978, 0.0650],
    [0.0000, 0.0000, 0.2978, 1.0000, 0.0208],
    [0.0000, 0.0673, 0.0650, 0.0208, 1.0000],
]

# Available treatment values (for the demo)
MEPS_TREATMENT_VALUES = {
    "Exercise": ["0.0", "1.0"],
    "CurrentlySmoke": ["0", "1"],
    "HoldHealthInsurance": ["1", "2", "3", "4", "5"],
    "Student": ["-1", "1"],
    "IsWorking": ["ActivelyWorking", "NotEmployed"],
    "LongSinceLastFluVaccination": ["In the past year", "1-2 years ago", "2-3 years ago", "More than 3 years ago"],
    "WearsSeatBelt": ["Always", "Nearly always", "Sometimes", "Seldom", "Never"],
    "TakesAspirinFrequently": ["0.0", "1.0"],
}
