/**
 * Global state management using Zustand
 */
import { create } from 'zustand';
import type {
  Session,
  DatasetInfo,
  DatasetDefaults,
  Config,
  DAG,
  DAGEdge,
  Job,
  ExplanationSummary,
  ExplanationDetail,
  WizardStep,
  FeatureConfig,
  GroupDefinition,
} from '../types';

// Analysis parameters type
interface AnalysisParams {
  k: number;
  threshold_support: number;
  jaccard_threshold: number;
}

interface AppState {
  // Session
  session: Session | null;
  setSession: (session: Session) => void;

  // Dataset
  datasetId: string | null;
  datasetInfo: DatasetInfo | null;
  datasetPreview: Record<string, unknown>[];
  datasetDefaults: DatasetDefaults | null;
  setDataset: (id: string, info: DatasetInfo, preview: Record<string, unknown>[], defaults?: DatasetDefaults | null) => void;

  // Config
  config: Config | null;
  setConfig: (config: Config) => void;

  // DAG
  dag: DAG | null;
  setDAG: (dag: DAG) => void;
  addEdge: (edge: DAGEdge) => void;
  removeEdge: (source: string, target: string) => void;
  resetDAG: () => void;

  // Job
  currentJob: Job | null;
  setCurrentJob: (job: Job | null) => void;

  // Results
  explanations: ExplanationSummary[];
  setExplanations: (explanations: ExplanationSummary[]) => void;
  selectedExplanation: ExplanationDetail | null;
  setSelectedExplanation: (exp: ExplanationDetail | null) => void;

  // Wizard
  currentStep: WizardStep;
  setCurrentStep: (step: WizardStep) => void;
  canProceed: () => boolean;

  // Feature configuration
  featureConfigs: FeatureConfig[];
  setFeatureConfigs: (configs: FeatureConfig[]) => void;
  toggleFeatureMutability: (featureName: string) => void;

  // Analysis parameters
  analysisParams: AnalysisParams;
  setAnalysisParams: (params: Partial<AnalysisParams>) => void;

  // Group swap functionality
  swapGroups: () => void;

  // Loading states
  isLoading: boolean;
  setIsLoading: (loading: boolean) => void;
  error: string | null;
  setError: (error: string | null) => void;

  // Reset
  reset: () => void;
}

const initialState = {
  session: null,
  datasetId: null,
  datasetInfo: null,
  datasetPreview: [],
  datasetDefaults: null,
  config: null,
  dag: null,
  currentJob: null,
  explanations: [],
  selectedExplanation: null,
  currentStep: 'welcome' as WizardStep,
  featureConfigs: [],
  analysisParams: {
    k: 5,
    threshold_support: 0.05,
    jaccard_threshold: 0.55,
  },
  isLoading: false,
  error: null,
};

export const useStore = create<AppState>((set, get) => ({
  ...initialState,

  setSession: (session) => set({ session }),

  setDataset: (id, info, preview, defaults = null) => {
    // Auto-generate feature configs from columns
    // Apply mutability defaults from paper datasets if available
    const treatments = defaults?.treatments || [];
    const subpopulations = defaults?.subpopulations || [];

    const configs: FeatureConfig[] = info.column_names.map((name) => {
      // If we have defaults, use them
      if (treatments.includes(name)) {
        return { name, mutability: 'mutable' as const };
      }
      if (subpopulations.includes(name)) {
        return { name, mutability: 'immutable' as const };
      }
      // Default to mutable if no specific default
      return { name, mutability: 'mutable' as const };
    });

    set({
      datasetId: id,
      datasetInfo: info,
      datasetPreview: preview,
      datasetDefaults: defaults,
      featureConfigs: configs,
    });
  },

  setConfig: (config) => set({ config }),

  setDAG: (dag) => set({ dag }),

  addEdge: (edge) => {
    const current = get().dag;
    if (!current) return;

    // Check if edge already exists
    const exists = current.edges.some(
      (e) => e.source === edge.source && e.target === edge.target
    );
    if (exists) return;

    set({
      dag: {
        ...current,
        edges: [...current.edges, edge],
      },
    });
  },

  removeEdge: (source, target) => {
    const current = get().dag;
    if (!current) return;

    set({
      dag: {
        ...current,
        edges: current.edges.filter(
          (e) => !(e.source === source && e.target === target)
        ),
      },
    });
  },

  resetDAG: () => {
    const current = get().dag;
    if (!current) return;

    set({
      dag: {
        ...current,
        edges: [],
      },
    });
  },

  setCurrentJob: (job) => set({ currentJob: job }),

  setExplanations: (explanations) => set({ explanations }),

  setSelectedExplanation: (exp) => set({ selectedExplanation: exp }),

  setCurrentStep: (step) => set({ currentStep: step }),

  canProceed: () => {
    const state = get();
    switch (state.currentStep) {
      case 'data':
        return state.datasetId !== null;
      case 'features':
        return state.config?.is_complete ?? false;
      case 'graph':
        return true; // DAG is optional
      case 'explanations':
        return false; // Last step
      default:
        return false;
    }
  },

  setFeatureConfigs: (configs) => set({ featureConfigs: configs }),

  toggleFeatureMutability: (featureName) => {
    const configs = get().featureConfigs;
    set({
      featureConfigs: configs.map((c) =>
        c.name === featureName
          ? { ...c, mutability: c.mutability === 'mutable' ? 'immutable' : 'mutable' }
          : c
      ),
    });
  },

  setAnalysisParams: (params) => {
    const current = get().analysisParams;
    set({ analysisParams: { ...current, ...params } });
  },

  swapGroups: () => {
    const current = get().config;
    if (!current) return;
    set({
      config: {
        ...current,
        group_a: current.group_b,
        group_b: current.group_a,
      },
    });
  },

  setIsLoading: (loading) => set({ isLoading: loading }),

  setError: (error) => set({ error }),

  reset: () => set(initialState),
}));
