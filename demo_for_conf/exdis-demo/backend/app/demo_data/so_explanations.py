"""
Mock data for SO dataset demo.
This provides pre-computed explanations for the video demo.
"""

SO_EXPLANATIONS = [
    {
        "id": "exp_0",
        "rank": 1,
        "explanation_text": "For White heterosexual individuals whose parents attended secondary school, TC growth is more influenced by hoping to become a manager in the next 5 years for analysts compared to back-end developers.",
        "subpopulation_str": "White heterosexual individuals whose parents attended secondary school",
        "treatment_str": "hoping to become a manager in the next 5 years",
        "conditions": [
            {"attribute": "RaceEthnicity_WhiteorofEuropeandescent", "operator": "=", "value": 1.0},
            {"attribute": "SexualOrientation", "operator": "=", "value": "Straight or heterosexual"},
            {"attribute": "EducationParents", "operator": "=", "value": "Secondary school (e.g. American high school, German Realschule or Gymnasium, etc.)"},
        ],
        "treatments": [
            {"attribute": "HopeFiveYears", "value": "Working as an engineering manager or other functional manager"}
        ],
        "avg1": 129749,
        "avg2": 110026,
        "ate1": 156722.89,
        "ate2": 31317.96,
        "score": 0.0627,
        "support": 0.12,
        "subpopulation_size": 1250,
    },
    {
        "id": "exp_1",
        "rank": 2,
        "explanation_text": "For White males aged between 18-24 years old, TC growth is more influenced by have 3-5 years in professional coding for analysts compared to back-end developers.",
        "subpopulation_str": "White males aged between 18-24 years old",
        "treatment_str": "have 3-5 years in professional coding",
        "conditions": [
            {"attribute": "Gender", "operator": "=", "value": "Male"},
            {"attribute": "Age", "operator": "=", "value": "18 - 24 years old"},
            {"attribute": "RaceEthnicity_WhiteorofEuropeandescent", "operator": "=", "value": 1.0},
        ],
        "treatments": [
            {"attribute": "YearsCodingProf", "value": "3-5 years"}
        ],
        "avg1": 90909,
        "avg2": 67754,
        "ate1": 76579.22,
        "ate2": 24448.01,
        "score": 0.0261,
        "support": 0.08,
        "subpopulation_size": 830,
    },
    {
        "id": "exp_2",
        "rank": 3,
        "explanation_text": "For males aged between 25-34 years old whose parents hold a bachelor degree, TC growth is more influenced by working in a company size between 100 - 499 workers for analysts compared to back-end developers.",
        "subpopulation_str": "males aged between 25-34 years old whose parents hold a bachelor degree",
        "treatment_str": "working in a company size between 100 - 499 workers",
        "conditions": [
            {"attribute": "Gender", "operator": "=", "value": "Male"},
            {"attribute": "Age", "operator": "=", "value": "25 - 34 years old"},
            {"attribute": "EducationParents", "operator": "=", "value": "Bachelor's degree (BA, BS, B.Eng., etc.)"},
        ],
        "treatments": [
            {"attribute": "CompanySize", "value": "100 to 499 employees"}
        ],
        "avg1": 105694,
        "avg2": 96085,
        "ate1": 70069.96,
        "ate2": 19933.80,
        "score": 0.0251,
        "support": 0.15,
        "subpopulation_size": 1560,
    },
    {
        "id": "exp_3",
        "rank": 4,
        "explanation_text": "For White heterosexual males aged between 25-34 years old whose parents hold a Master degree, TC growth is more influenced by not having coding as a hobby for analysts compared to back-end developers.",
        "subpopulation_str": "White heterosexual males aged between 25-34 years old whose parents hold a Master degree",
        "treatment_str": "not having coding as a hobby",
        "conditions": [
            {"attribute": "Gender", "operator": "=", "value": "Male"},
            {"attribute": "Age", "operator": "=", "value": "25 - 34 years old"},
            {"attribute": "SexualOrientation", "operator": "=", "value": "Straight or heterosexual"},
            {"attribute": "EducationParents", "operator": "=", "value": "Master's degree (MA, MS, M.Eng., MBA, etc.)"},
            {"attribute": "RaceEthnicity_WhiteorofEuropeandescent", "operator": "=", "value": 1.0},
        ],
        "treatments": [
            {"attribute": "Hobby", "value": "No"}
        ],
        "avg1": 117879,
        "avg2": 103957,
        "ate1": 83766.31,
        "ate2": 43867.18,
        "score": 0.0199,
        "support": 0.06,
        "subpopulation_size": 620,
    },
    {
        "id": "exp_4",
        "rank": 5,
        "explanation_text": "For White individuals aged between 25-34, TC growth is more influenced by working 6-8 years in professional coding for analysts compared to back-end developers.",
        "subpopulation_str": "White individuals aged between 25-34",
        "treatment_str": "working 6-8 years in professional coding",
        "conditions": [
            {"attribute": "Age", "operator": "=", "value": "25 - 34 years old"},
            {"attribute": "RaceEthnicity_WhiteorofEuropeandescent", "operator": "=", "value": 1.0},
        ],
        "treatments": [
            {"attribute": "YearsCodingProf", "value": "6-8 years"}
        ],
        "avg1": 115777,
        "avg2": 105988,
        "ate1": 43766.03,
        "ate2": 10571.22,
        "score": 0.0166,
        "support": 0.18,
        "subpopulation_size": 1870,
    },
]

# Global averages for SO dataset
SO_GLOBAL_STATS = {
    "global_group_a": 106542,  # Data/Business Analysts average salary
    "global_group_b": 96609,   # Back-end developers average salary
    "global_disparity": 9933,
    "total_rows": 30445,
}

# Available values for editing conditions (for the demo)
SO_ATTRIBUTE_VALUES = {
    "Gender": ["Male", "Female", "Non-binary"],
    "Age": ["Under 18 years old", "18 - 24 years old", "25 - 34 years old", "35 - 44 years old", "45 - 54 years old", "55 - 64 years old"],
    "SexualOrientation": ["Straight or heterosexual", "Bisexual", "Gay or Lesbian", "Other"],
    "EducationParents": [
        "Less than secondary school",
        "Secondary school (e.g. American high school, German Realschule or Gymnasium, etc.)",
        "Some college/university study without earning a degree",
        "Bachelor's degree (BA, BS, B.Eng., etc.)",
        "Master's degree (MA, MS, M.Eng., MBA, etc.)",
        "Professional degree (JD, MD, etc.)",
        "Doctoral degree (Ph.D, Ed.D., etc.)"
    ],
    "RaceEthnicity_WhiteorofEuropeandescent": [0.0, 1.0],
    "RaceEthnicity_BlackorofAfricandescent": [0.0, 1.0],
    "RaceEthnicity_EastAsian": [0.0, 1.0],
    "RaceEthnicity_SouthAsian": [0.0, 1.0],
    "RaceEthnicity_HispanicorLatino/Latina": [0.0, 1.0],
    "Country": ["United States", "United Kingdom", "Germany", "India", "Canada", "Other"],
}

# Jaccard similarity matrix for explanations (from outputs/so/jaccard_matrix.csv)
# Shows how similar each pair of explanations is (lower = more diverse)
SO_JACCARD_MATRIX = [
    [1.0000, 0.1088, 0.5253, 0.1521, 0.0000],
    [0.1088, 1.0000, 0.1460, 0.2057, 0.0413],
    [0.5253, 0.1460, 1.0000, 0.1698, 0.0000],
    [0.1521, 0.2057, 0.1698, 1.0000, 0.1137],
    [0.0000, 0.0413, 0.0000, 0.1137, 1.0000],
]

# Available treatment values (for the demo)
SO_TREATMENT_VALUES = {
    "YearsCodingProf": ["0-2 years", "3-5 years", "6-8 years", "9-11 years", "12-14 years", "15+ years"],
    "HopeFiveYears": [
        "Working in a different or more specialized technical role",
        "Working as an engineering manager or other functional manager",
        "Working as a founder or co-founder",
        "Doing the same work",
        "Retired"
    ],
    "CompanySize": [
        "Fewer than 10 employees",
        "10 to 19 employees",
        "20 to 99 employees",
        "100 to 499 employees",
        "500 to 999 employees",
        "1,000 to 4,999 employees",
        "5,000 to 9,999 employees",
        "10,000 or more employees"
    ],
    "Hobby": ["Yes", "No"],
    "FormalEducation": [
        "Primary/elementary school",
        "Secondary school",
        "Some college/university study without earning a degree",
        "Associate degree",
        "Bachelor's degree",
        "Master's degree",
        "Professional degree",
        "Doctoral degree"
    ],
    "Exercise": ["I don't typically exercise", "1 - 2 times per week", "3 - 4 times per week", "Daily or almost every day"],
}
