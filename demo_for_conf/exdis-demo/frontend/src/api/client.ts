/**
 * API Client for ExDis Backend
 */
import axios, { AxiosInstance } from 'axios';
import type {
  Session,
  DatasetInfo,
  DatasetDefaults,
  ColumnValues,
  Config,
  FeatureConfig,
  GroupDefinition,
  DAG,
  DAGEdge,
  Job,
  JobParams,
  ExplanationSummary,
  ExplanationDetail,
  SubpopulationCondition,
  Treatment,
  SimulationResult,
} from '../types';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

class ApiClient {
  private client: AxiosInstance;

  constructor() {
    this.client = axios.create({
      baseURL: API_BASE_URL,
      headers: {
        'Content-Type': 'application/json',
      },
    });
  }

  // ==========================================================================
  // Sessions
  // ==========================================================================

  async createSession(): Promise<Session> {
    const response = await this.client.post('/sessions');
    return response.data;
  }

  async getSession(sessionId: string): Promise<Session> {
    const response = await this.client.get(`/sessions/${sessionId}`);
    return response.data;
  }

  // ==========================================================================
  // Datasets
  // ==========================================================================

  async uploadDataset(sessionId: string, file: File): Promise<{
    dataset_id: string;
    info: DatasetInfo;
    preview: Record<string, unknown>[];
    defaults?: DatasetDefaults | null;
  }> {
    const formData = new FormData();
    formData.append('file', file);

    const response = await this.client.post(
      `/datasets/upload?session_id=${sessionId}`,
      formData,
      {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      }
    );
    return response.data;
  }

  async loadSampleDataset(sessionId: string, datasetName: string = 'demo'): Promise<{
    dataset_id: string;
    info: DatasetInfo;
    preview: Record<string, unknown>[];
    defaults?: DatasetDefaults | null;
  }> {
    const response = await this.client.post(
      `/datasets/sample?session_id=${sessionId}&dataset_name=${datasetName}`
    );
    return response.data;
  }

  async getColumnValues(datasetId: string, column: string): Promise<ColumnValues> {
    const response = await this.client.get(
      `/datasets/${datasetId}/values?column=${encodeURIComponent(column)}`
    );
    return response.data;
  }

  // ==========================================================================
  // Config
  // ==========================================================================

  async saveConfig(sessionId: string, config: {
    outcome_column: string;
    group_a: GroupDefinition;
    group_b: GroupDefinition;
    features: FeatureConfig[];
  }): Promise<Config> {
    const response = await this.client.post(
      `/config?session_id=${sessionId}`,
      config
    );
    return response.data;
  }

  async getConfig(sessionId: string): Promise<Config> {
    const response = await this.client.get(`/config?session_id=${sessionId}`);
    return response.data;
  }

  // ==========================================================================
  // DAG
  // ==========================================================================

  async saveDAG(sessionId: string, nodes: string[], edges: DAGEdge[]): Promise<DAG> {
    const response = await this.client.post(
      `/dag?session_id=${sessionId}`,
      { nodes, edges }
    );
    return response.data;
  }

  async getDAG(sessionId: string): Promise<DAG> {
    const response = await this.client.get(`/dag?session_id=${sessionId}`);
    return response.data;
  }

  async suggestDAG(sessionId: string): Promise<{
    nodes: string[];
    edges: DAGEdge[];
    method: string;
    confidence: number;
  }> {
    const response = await this.client.post(`/dag/suggest?session_id=${sessionId}`);
    return response.data;
  }

  async loadSampleDAG(sessionId: string, datasetName: string): Promise<DAG> {
    const response = await this.client.post(
      `/dag/load-sample?session_id=${sessionId}&dataset_name=${datasetName}`
    );
    return response.data;
  }

  async uploadDAG(sessionId: string, file: File): Promise<DAG> {
    const formData = new FormData();
    formData.append('file', file);

    const response = await this.client.post(
      `/dag/upload?session_id=${sessionId}`,
      formData,
      {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      }
    );
    return response.data;
  }

  async generateDefaultDAG(sessionId: string): Promise<DAG> {
    const response = await this.client.post(`/dag/generate-default?session_id=${sessionId}`);
    return response.data;
  }

  async saveDAGAsDot(sessionId: string, datasetName?: string): Promise<{
    success: boolean;
    path: string;
    message: string;
  }> {
    let url = `/dag/save-dot?session_id=${sessionId}`;
    if (datasetName) {
      url += `&dataset_name=${datasetName}`;
    }
    const response = await this.client.post(url);
    return response.data;
  }

  // ==========================================================================
  // Jobs
  // ==========================================================================

  async createExDisJob(sessionId: string, params: JobParams): Promise<Job> {
    const response = await this.client.post(
      `/jobs/exdis?session_id=${sessionId}`,
      params
    );
    return response.data;
  }

  async getJobStatus(jobId: string): Promise<Job> {
    const response = await this.client.get(`/jobs/${jobId}`);
    return response.data;
  }

  // ==========================================================================
  // Results
  // ==========================================================================

  async getExplanations(jobId: string): Promise<{
    job_id: string;
    total: number;
    explanations: ExplanationSummary[];
  }> {
    const response = await this.client.get(`/results/${jobId}/explanations`);
    return response.data;
  }

  async getExplanationDetail(jobId: string, expId: string): Promise<ExplanationDetail> {
    const response = await this.client.get(`/results/${jobId}/explanations/${expId}`);
    return response.data;
  }

  // ==========================================================================
  // Recompute
  // ==========================================================================

  async recomputeExplanation(
    sessionId: string,
    conditions: SubpopulationCondition[],
    treatment?: Treatment
  ): Promise<{
    explanation: ExplanationDetail;
    is_valid: boolean;
    warnings: string[];
  }> {
    const response = await this.client.post(
      `/explanations/recompute?session_id=${sessionId}`,
      { conditions, treatment }
    );
    return response.data;
  }

  // ==========================================================================
  // Simulation
  // ==========================================================================

  async simulate(
    sessionId: string,
    conditions: SubpopulationCondition[],
    treatmentAttribute: string,
    interventionValue: unknown
  ): Promise<SimulationResult> {
    const response = await this.client.post(
      `/simulate?session_id=${sessionId}`,
      {
        conditions,
        treatment_attribute: treatmentAttribute,
        intervention_value: interventionValue,
      }
    );
    return response.data;
  }

  // ==========================================================================
  // Demo
  // ==========================================================================

  async getAttributeOptions(datasetName: string = 'meps'): Promise<{
    attributes: Record<string, (string | number)[]>;
    treatments: Record<string, (string | number)[]>;
  }> {
    const response = await this.client.get(`/demo/attribute-options?dataset_name=${datasetName}`);
    return response.data;
  }

  async getJaccardMatrix(datasetName: string = 'meps'): Promise<{
    matrix: number[][];
    labels: string[];
  }> {
    const response = await this.client.get(`/demo/jaccard-matrix?dataset_name=${datasetName}`);
    return response.data;
  }
}

export const api = new ApiClient();
