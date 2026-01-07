"""
LLM-based Explanation Generator

Converts technical algorithm output (clustering_results.csv format) to
human-readable explanations (clustering_explanations.csv format).

Recommended LLMs (in order of preference):
1. Claude 3.5 Sonnet (claude-3-5-sonnet-20241022) - Best quality/cost balance
2. GPT-4o-mini - Faster, cheaper, good for structured tasks
3. Claude 3 Haiku - Fastest, cheapest, sufficient for this task

For production: Use Claude 3 Haiku or GPT-4o-mini for cost efficiency.
For highest quality: Use Claude 3.5 Sonnet or GPT-4o.
"""

import os
import json
import ast
import pandas as pd
from typing import Dict, List, Optional, Tuple
import anthropic
# import openai  # Uncomment if using OpenAI


# ============================================================================
# Configuration
# ============================================================================

# Choose your LLM provider: "anthropic" or "openai"
LLM_PROVIDER = "anthropic"

# Model selection
ANTHROPIC_MODEL = "claude-3-5-sonnet-20241022"  # Best quality
# ANTHROPIC_MODEL = "claude-3-haiku-20240307"   # Fastest, cheapest

OPENAI_MODEL = "gpt-4o-mini"  # Good balance
# OPENAI_MODEL = "gpt-4o"      # Highest quality


# ============================================================================
# Prompt Template
# ============================================================================

SYSTEM_PROMPT = """You are an expert at converting technical data analysis results into clear, human-readable explanations.

Your task is to transform algorithm output about disparity analysis into natural language that non-technical stakeholders can understand.

CONTEXT:
- We are analyzing disparities between two groups (e.g., Group A: Data Analysts, Group B: Back-end Developers)
- The algorithm identifies subpopulations where disparities are significant
- Each result includes a subpopulation definition and a treatment (factor that influences the outcome)

OUTPUT FORMAT:
You must return a JSON object with exactly these fields:
{
  "explanation": "Full sentence explanation",
  "subpopulation_str": "Human-readable subpopulation description",
  "treatment_str": "Human-readable treatment description"
}

RULES FOR TRANSFORMATION:

1. SUBPOPULATION TRANSFORMATION:
   - Convert dictionary keys to natural language
   - 'Gender': 'Male' → "males" or "male individuals"
   - 'Age': '25 - 34 years old' → "aged between 25-34 years old"
   - 'RaceEthnicity_WhiteorofEuropeandescent': 1.0 → "White" or "White individuals"
   - 'EducationParents': "Bachelor's degree..." → "whose parents hold a bachelor's degree"
   - 'SexualOrientation': 'Straight or heterosexual' → "heterosexual"
   - Combine multiple attributes naturally: "White males aged between 25-34"

2. TREATMENT TRANSFORMATION:
   - Convert tuple format to natural language
   - ('YearsCodingProf', '3-5 years') → "having 3-5 years in professional coding"
   - ('HopeFiveYears', 'Working as an engineering manager...') → "hoping to become a manager in the next 5 years"
   - ('CompanySize', '100 to 499 employees') → "working in a company with 100-499 employees"
   - ('Hobby', 'No') → "not having coding as a hobby"
   - ('Hobby', 'Yes') → "having coding as a hobby"

3. EXPLANATION SENTENCE FORMAT:
   "For [subpopulation], [outcome] is more influenced by [treatment] for [group_a] compared to [group_b]."

   Example: "For White males aged between 25-34, salary growth is more influenced by having 5+ years of experience for analysts compared to back-end developers."

4. STYLE GUIDELINES:
   - Use lowercase for demographic descriptions (except proper nouns like "White")
   - Be concise but complete
   - Maintain professional tone
   - Avoid technical jargon
"""


USER_PROMPT_TEMPLATE = """Convert this algorithm result to a human-readable explanation:

SUBPOPULATION (technical format):
{subpop}

TREATMENT (technical format):
{treatment}

ADDITIONAL CONTEXT:
- Outcome variable: {outcome}
- Group A name: {group_a_name}
- Group B name: {group_b_name}
- ATE for Group A: {ate1}
- ATE for Group B: {ate2}

Return ONLY the JSON object with explanation, subpopulation_str, and treatment_str."""


# ============================================================================
# LLM Client Functions
# ============================================================================

def call_anthropic(
    system_prompt: str,
    user_prompt: str,
    model: str = ANTHROPIC_MODEL,
    max_tokens: int = 1024,
    temperature: float = 0.3
) -> str:
    """Call Anthropic Claude API."""
    client = anthropic.Anthropic(
        api_key=os.environ.get("ANTHROPIC_API_KEY")
    )

    message = client.messages.create(
        model=model,
        max_tokens=max_tokens,
        temperature=temperature,
        system=system_prompt,
        messages=[
            {"role": "user", "content": user_prompt}
        ]
    )

    return message.content[0].text


def call_openai(
    system_prompt: str,
    user_prompt: str,
    model: str = OPENAI_MODEL,
    max_tokens: int = 1024,
    temperature: float = 0.3
) -> str:
    """Call OpenAI API."""
    import openai

    client = openai.OpenAI(
        api_key=os.environ.get("OPENAI_API_KEY")
    )

    response = client.chat.completions.create(
        model=model,
        max_tokens=max_tokens,
        temperature=temperature,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
    )

    return response.choices[0].message.content


def call_llm(system_prompt: str, user_prompt: str) -> str:
    """Call the configured LLM provider."""
    if LLM_PROVIDER == "anthropic":
        return call_anthropic(system_prompt, user_prompt)
    elif LLM_PROVIDER == "openai":
        return call_openai(system_prompt, user_prompt)
    else:
        raise ValueError(f"Unknown LLM provider: {LLM_PROVIDER}")


# ============================================================================
# Main Transformation Functions
# ============================================================================

def parse_subpop(subpop_str: str) -> Dict:
    """Parse subpopulation string to dictionary."""
    try:
        # Handle string representation of dict
        return ast.literal_eval(subpop_str)
    except:
        return {"raw": subpop_str}


def parse_treatment(treatment_str: str) -> List[Tuple]:
    """Parse treatment string to list of tuples."""
    try:
        # Handle string representation of tuple
        result = ast.literal_eval(treatment_str)
        if isinstance(result, tuple):
            return list(result)
        return [result]
    except:
        return [("raw", treatment_str)]


def generate_single_explanation(
    subpop: str,
    treatment: str,
    ate1: float,
    ate2: float,
    outcome: str = "salary",
    group_a_name: str = "analysts",
    group_b_name: str = "back-end developers"
) -> Dict[str, str]:
    """
    Generate a human-readable explanation for a single result row.

    Args:
        subpop: Subpopulation definition (dict-like string)
        treatment: Treatment definition (tuple-like string)
        ate1: Average Treatment Effect for Group A
        ate2: Average Treatment Effect for Group B
        outcome: Name of the outcome variable
        group_a_name: Human-readable name for Group A
        group_b_name: Human-readable name for Group B

    Returns:
        Dict with 'explanation', 'subpopulation_str', 'treatment_str'
    """
    user_prompt = USER_PROMPT_TEMPLATE.format(
        subpop=subpop,
        treatment=treatment,
        outcome=outcome,
        group_a_name=group_a_name,
        group_b_name=group_b_name,
        ate1=ate1,
        ate2=ate2
    )

    response = call_llm(SYSTEM_PROMPT, user_prompt)

    # Parse JSON response
    try:
        # Find JSON in response (in case LLM adds extra text)
        start = response.find('{')
        end = response.rfind('}') + 1
        json_str = response[start:end]
        result = json.loads(json_str)
        return {
            "explanation": result.get("explanation", ""),
            "subpopulation_str": result.get("subpopulation_str", ""),
            "treatment_str": result.get("treatment_str", "")
        }
    except json.JSONDecodeError:
        # Fallback if JSON parsing fails
        return {
            "explanation": response,
            "subpopulation_str": subpop,
            "treatment_str": treatment
        }


def transform_results_to_explanations(
    input_df: pd.DataFrame,
    outcome: str = "salary",
    group_a_name: str = "analysts",
    group_b_name: str = "back-end developers",
    avg1_col: Optional[str] = None,
    avg2_col: Optional[str] = None
) -> pd.DataFrame:
    """
    Transform a DataFrame from clustering_results format to clustering_explanations format.

    Args:
        input_df: DataFrame with columns: subpop, treatment_combo, ate1, ate2, score, cluster
        outcome: Name of the outcome variable for explanations
        group_a_name: Human-readable name for Group A
        group_b_name: Human-readable name for Group B
        avg1_col: Column name for Group A average (if different from ate1)
        avg2_col: Column name for Group B average (if different from ate2)

    Returns:
        DataFrame with columns: explanation, subpopulation_str, treatment_str, avg1, avg2
    """
    results = []

    for idx, row in input_df.iterrows():
        subpop = row.get('subpop', '')
        treatment = row.get('treatment_combo', '')
        ate1 = row.get('ate1', 0)
        ate2 = row.get('ate2', 0)

        # Generate explanation using LLM
        explanation_data = generate_single_explanation(
            subpop=subpop,
            treatment=treatment,
            ate1=ate1,
            ate2=ate2,
            outcome=outcome,
            group_a_name=group_a_name,
            group_b_name=group_b_name
        )

        # Get averages (use provided columns or calculate from ATE)
        if avg1_col and avg1_col in row:
            avg1 = row[avg1_col]
        else:
            avg1 = ate1  # Use ATE as fallback

        if avg2_col and avg2_col in row:
            avg2 = row[avg2_col]
        else:
            avg2 = ate2  # Use ATE as fallback

        results.append({
            "explanation": explanation_data["explanation"],
            "subpopulation_str": explanation_data["subpopulation_str"],
            "treatment_str": explanation_data["treatment_str"],
            "avg1": avg1,
            "avg2": avg2
        })

    return pd.DataFrame(results)


def transform_csv_file(
    input_path: str,
    output_path: str,
    outcome: str = "salary",
    group_a_name: str = "analysts",
    group_b_name: str = "back-end developers"
) -> None:
    """
    Read a clustering_results CSV, transform it, and save as clustering_explanations CSV.

    Args:
        input_path: Path to input CSV (clustering_results format)
        output_path: Path to output CSV (clustering_explanations format)
        outcome: Name of the outcome variable
        group_a_name: Human-readable name for Group A
        group_b_name: Human-readable name for Group B
    """
    # Read input
    input_df = pd.read_csv(input_path)

    # Transform
    output_df = transform_results_to_explanations(
        input_df,
        outcome=outcome,
        group_a_name=group_a_name,
        group_b_name=group_b_name
    )

    # Save output
    output_df.to_csv(output_path, index=False)
    print(f"Transformed {len(output_df)} rows. Saved to {output_path}")


# ============================================================================
# Batch Processing with Rate Limiting
# ============================================================================

async def transform_results_to_explanations_async(
    input_df: pd.DataFrame,
    outcome: str = "salary",
    group_a_name: str = "analysts",
    group_b_name: str = "back-end developers",
    batch_size: int = 5,
    delay_seconds: float = 1.0
) -> pd.DataFrame:
    """
    Async version with rate limiting for large datasets.

    Args:
        input_df: Input DataFrame
        outcome: Outcome variable name
        group_a_name: Group A name
        group_b_name: Group B name
        batch_size: Number of requests per batch
        delay_seconds: Delay between batches

    Returns:
        Transformed DataFrame
    """
    import asyncio

    results = []
    total = len(input_df)

    for i in range(0, total, batch_size):
        batch = input_df.iloc[i:i+batch_size]

        for idx, row in batch.iterrows():
            explanation_data = generate_single_explanation(
                subpop=row.get('subpop', ''),
                treatment=row.get('treatment_combo', ''),
                ate1=row.get('ate1', 0),
                ate2=row.get('ate2', 0),
                outcome=outcome,
                group_a_name=group_a_name,
                group_b_name=group_b_name
            )

            results.append({
                "explanation": explanation_data["explanation"],
                "subpopulation_str": explanation_data["subpopulation_str"],
                "treatment_str": explanation_data["treatment_str"],
                "avg1": row.get('ate1', 0),
                "avg2": row.get('ate2', 0)
            })

        # Rate limiting
        if i + batch_size < total:
            print(f"Processed {min(i+batch_size, total)}/{total} rows...")
            await asyncio.sleep(delay_seconds)

    return pd.DataFrame(results)


# ============================================================================
# Example Usage
# ============================================================================

if __name__ == "__main__":
    # Example: Transform a single row
    example_subpop = "{'Gender': 'Male', 'Age': '25 - 34 years old', 'RaceEthnicity_WhiteorofEuropeandescent': 1.0}"
    example_treatment = "(('YearsCodingProf', '6-8 years'),)"

    print("Testing single explanation generation...")
    result = generate_single_explanation(
        subpop=example_subpop,
        treatment=example_treatment,
        ate1=43766.02,
        ate2=10571.22,
        outcome="salary",
        group_a_name="analysts",
        group_b_name="back-end developers"
    )

    print("\nResult:")
    print(f"Explanation: {result['explanation']}")
    print(f"Subpopulation: {result['subpopulation_str']}")
    print(f"Treatment: {result['treatment_str']}")
