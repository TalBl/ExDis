/**
 * TypeScript type definitions for ExDis
 */

// ============================================================================
// Session Types
// ============================================================================

export interface Session {
  session_id: string;
  created_at: string;
  status: string;
}

// ============================================================================
// Dataset Types
// ============================================================================

export interface DatasetInfo {
  id: string;
  name: string;
  rows: number;
  columns: number;
  column_names: string[];
  numeric_columns: string[];  // Columns with numeric data types
}

export interface DatasetPreview {
  info: DatasetInfo;
  preview: Record<string, unknown>[];
}

// GroupCondition needs to be defined before GroupDefinitionDefault
export interface GroupCondition {
  attribute: string;
  operator: '=' | '!=' | '>' | '<' | '>=' | '<=' | 'contains' | 'not contains';
  value: unknown;
}

export interface GroupDefinitionDefault {
  is_all: boolean;
  conditions: GroupCondition[];
  logic: 'AND' | 'OR';
  label?: string | null;  // Human-readable label for this group
}

export interface DatasetDefaults {
  outcome: string | null;
  // Group definitions with conditions
  group_a: GroupDefinitionDefault | null;
  group_b: GroupDefinitionDefault | null;
  // Feature mutability from full.py
  treatments: string[];  // Mutable features
  subpopulations: string[];  // Immutable features
}

export interface ColumnValues {
  column: string;
  values: unknown[];
  count: number;
}

// ============================================================================
// Config Types
// ============================================================================

export type FeatureMutability = 'immutable' | 'mutable';

export interface FeatureConfig {
  name: string;
  mutability: FeatureMutability;
}

export interface GroupDefinition {
  is_all: boolean;  // If true, group includes all data
  conditions: GroupCondition[];
  logic: 'AND' | 'OR';
}

export interface Config {
  outcome_column: string | null;
  group_a: GroupDefinition | null;
  group_b: GroupDefinition | null;
  features: FeatureConfig[];
  is_complete: boolean;
}

// ============================================================================
// DAG Types
// ============================================================================

export interface DAGEdge {
  source: string;
  target: string;
}

export interface DAG {
  nodes: string[];
  edges: DAGEdge[];
  is_acyclic: boolean;
  warnings: string[];
}

// ============================================================================
// Job Types
// ============================================================================

export type JobStatus = 'pending' | 'running' | 'completed' | 'failed';

export interface Job {
  job_id: string;
  status: JobStatus;
  progress: number;
  message?: string;
  created_at: string;
  completed_at?: string;
}

// Scenario filter options:
// - no_filter: Show all subpopulations (default for user uploads)
// - investigating_trend: Find subpops where disparity follows same direction as global (SO default)
// - debugging_bias: Find subpops where disparity is reversed compared to global (MEPS default)
// - reverse_trends: Find subpops where ATE effects have opposite signs between groups (ACS default)
export type ScenarioFilter = 'no_filter' | 'investigating_trend' | 'debugging_bias' | 'reverse_trends';

export interface JobParams {
  k: number;
  threshold_support: number;
  jaccard_threshold: number;
  scenario?: ScenarioFilter;
}

// ============================================================================
// Explanation Types
// ============================================================================

export interface SubpopulationCondition {
  attribute: string;
  operator: string;
  value: unknown;
}

export interface Treatment {
  attribute: string;
  value: unknown;
}

export interface DisparityData {
  global_group_a: number;
  global_group_b: number;
  global_disparity: number;
  local_group_a: number;
  local_group_b: number;
  local_disparity: number;
}

export interface CausalPathStep {
  from_node: string;
  to_node: string;
}

export interface ExplanationSummary {
  id: string;
  rank: number;
  conditions: SubpopulationCondition[];
  conditions_str: string;
  support: number;
  disparity: number;
  disparity_direction: string;
  score: number;
  treatments: Treatment[];
  // Extra fields for demo display
  explanation_text?: string;  // Full human-readable explanation
  subpopulation_str?: string;  // Human-readable subpopulation description
  treatment_str?: string;  // Human-readable treatment description
}

export interface ExplanationDetail {
  id: string;
  rank: number;
  conditions: SubpopulationCondition[];
  conditions_str: string;
  support: number;
  subpopulation_size: number;
  disparity_data: DisparityData;
  treatments: Treatment[];
  treatment_effects: Record<string, Record<string, number>>;
  causal_path: CausalPathStep[];
  score: number;
}

// ============================================================================
// Simulation Types
// ============================================================================

export interface SimulationResult {
  before_disparity: number;
  after_disparity: number;
  disparity_change: number;
  disparity_change_percent: number;
  explanation_text: string;
  affected_subpopulation_size: number;
  causal_path: CausalPathStep[];
  chart_data: {
    labels: string[];
    before: number[];
    after: number[];
    treatment: string;
    intervention_value: unknown;
  };
}

// ============================================================================
// UI Types
// ============================================================================

export type WizardStep = 'welcome' | 'data' | 'features' | 'graph' | 'explanations';

export interface WizardState {
  currentStep: WizardStep;
  dataComplete: boolean;
  featuresComplete: boolean;
  graphComplete: boolean;
}
