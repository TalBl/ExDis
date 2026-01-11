import { useState, useCallback, useRef, useEffect, ChangeEvent } from 'react';
import { useStore } from '../store/useStore';
import { api } from '../api/client';
import { HelpPanel } from '../components/HelpPanel';
import type { DAGEdge, FeatureConfig } from '../types';

// Node colors by type
const NODE_COLORS = {
  outcome: '#ef4444',    // Red for outcome
  mutable: '#22c55e',    // Green for mutable features
  immutable: '#6b7280',  // Gray for immutable features
};

// Cytoscape component (simplified for this demo)
function CytoscapeGraph({
  nodes,
  edges,
  onAddEdge,
  onRemoveEdge,
  outcomeColumn,
  features,
}: {
  nodes: string[];
  edges: DAGEdge[];
  onAddEdge: (source: string, target: string) => void;
  onRemoveEdge: (source: string, target: string) => void;
  outcomeColumn?: string;
  features?: FeatureConfig[];
}) {
  const containerRef = useRef<HTMLDivElement>(null);
  const [selectedNode, setSelectedNode] = useState<string | null>(null);
  const [cy, setCy] = useState<unknown>(null);

  // Determine node type
  const getNodeType = (nodeId: string): 'outcome' | 'mutable' | 'immutable' => {
    if (outcomeColumn && nodeId === outcomeColumn) {
      return 'outcome';
    }
    if (features) {
      const feature = features.find(f => f.name === nodeId);
      if (feature) {
        return feature.mutability === 'mutable' ? 'mutable' : 'immutable';
      }
    }
    return 'immutable'; // Default to immutable
  };

  useEffect(() => {
    const loadCytoscape = async () => {
      try {
        const cytoscape = (await import('cytoscape')).default;

        if (!containerRef.current) return;

        const cyInstance = cytoscape({
          container: containerRef.current,
          elements: [
            ...nodes.map((node) => ({
              data: {
                id: node,
                label: node,
                nodeType: getNodeType(node),
              },
            })),
            ...edges.map((edge, idx) => ({
              data: {
                id: `edge-${idx}`,
                source: edge.source,
                target: edge.target,
              },
            })),
          ],
          style: [
            // Outcome nodes (red)
            {
              selector: 'node[nodeType="outcome"]',
              style: {
                'background-color': NODE_COLORS.outcome,
                'label': 'data(label)',
                'color': '#1f2937',
                'text-valign': 'bottom',
                'text-margin-y': 6,
                'font-size': '9px',
                'font-weight': 'bold',
                'width': 22,
                'height': 22,
                'text-wrap': 'wrap',
                'text-max-width': '60px',
                'border-width': 2,
                'border-color': '#dc2626',
              },
            },
            // Mutable nodes (green)
            {
              selector: 'node[nodeType="mutable"]',
              style: {
                'background-color': NODE_COLORS.mutable,
                'label': 'data(label)',
                'color': '#1f2937',
                'text-valign': 'bottom',
                'text-margin-y': 6,
                'font-size': '9px',
                'font-weight': 'bold',
                'width': 18,
                'height': 18,
                'text-wrap': 'wrap',
                'text-max-width': '60px',
              },
            },
            // Immutable nodes (gray)
            {
              selector: 'node[nodeType="immutable"]',
              style: {
                'background-color': NODE_COLORS.immutable,
                'label': 'data(label)',
                'color': '#1f2937',
                'text-valign': 'bottom',
                'text-margin-y': 6,
                'font-size': '9px',
                'font-weight': 'bold',
                'width': 18,
                'height': 18,
                'text-wrap': 'wrap',
                'text-max-width': '60px',
              },
            },
            {
              selector: 'node:selected',
              style: {
                'border-width': 4,
                'border-color': '#3b82f6',
              },
            },
            {
              selector: 'edge',
              style: {
                'width': 1.5,
                'line-color': '#9ca3af',
                'target-arrow-color': '#6b7280',
                'target-arrow-shape': 'triangle',
                'curve-style': 'bezier',
                'arrow-scale': 0.8,
              },
            },
            {
              selector: 'edge:selected',
              style: {
                'line-color': '#ef4444',
                'target-arrow-color': '#ef4444',
                'width': 2,
              },
            },
          ],
          layout: {
            name: 'breadthfirst',
            directed: true,
            padding: 30,
            spacingFactor: 1.0,
            avoidOverlap: true,
            nodeDimensionsIncludeLabels: true,
          },
        });

        // Node click handler
        cyInstance.on('tap', 'node', (evt: unknown) => {
          const nodeId = (evt as { target: { id: () => string } }).target.id();
          if (selectedNode && selectedNode !== nodeId) {
            onAddEdge(selectedNode, nodeId);
            setSelectedNode(null);
            cyInstance.elements().unselect();
          } else {
            setSelectedNode(nodeId);
          }
        });

        // Edge click handler
        cyInstance.on('tap', 'edge', (evt: unknown) => {
          const edge = (evt as { target: { data: () => { source: string; target: string } } }).target;
          const data = edge.data();
          onRemoveEdge(data.source, data.target);
        });

        // Background click to deselect
        cyInstance.on('tap', (evt: unknown) => {
          if ((evt as { target: unknown }).target === cyInstance) {
            setSelectedNode(null);
          }
        });

        setCy(cyInstance);
      } catch (err) {
        console.error('Failed to load Cytoscape:', err);
      }
    };

    loadCytoscape();

    return () => {
      if (cy && typeof (cy as { destroy: () => void }).destroy === 'function') {
        (cy as { destroy: () => void }).destroy();
      }
    };
  }, [nodes, edges, selectedNode, onAddEdge, onRemoveEdge, outcomeColumn, features]);

  return (
    <div className="relative">
      <div ref={containerRef} className="cytoscape-container" />
      {selectedNode && (
        <div className="absolute top-2 left-2 bg-green-100 text-green-800 px-3 py-1 rounded-full text-sm">
          Selected: {selectedNode} - Click another node to create edge
        </div>
      )}
    </div>
  );
}

export function GraphPage() {
  const {
    session,
    datasetInfo,
    dag,
    setDAG,
    addEdge,
    removeEdge,
    resetDAG,
    config,
    setCurrentStep,
    setIsLoading,
    setError,
    isLoading,
    analysisParams,
    setCurrentJob,
    setExplanations,
    setSelectedExplanation,
  } = useStore();

  const [warnings, setWarnings] = useState<string[]>([]);
  const [graphLoaded, setGraphLoaded] = useState(false);
  const [graphSource, setGraphSource] = useState<string>('');
  const [edgesExpanded, setEdgesExpanded] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  // Determine if this is a sample dataset
  const getSampleDatasetName = (): string | null => {
    if (!datasetInfo?.name) return null;
    const name = datasetInfo.name.toLowerCase();
    if (name.includes('meps')) return 'meps';
    if (name.includes('so') || name.includes('stack overflow')) return 'so';
    if (name.includes('acs') || name.includes('american community')) return 'acs';
    return null;
  };

  // Load initial graph on mount
  useEffect(() => {
    if (!session || graphLoaded || !datasetInfo) return;

    const loadInitialGraph = async () => {
      setIsLoading(true);
      try {
        const sampleName = getSampleDatasetName();

        if (sampleName) {
          // Load from sample dataset's DOT file
          const result = await api.loadSampleDAG(session.session_id, sampleName);
          setDAG(result);
          setGraphSource(`Loaded from ${sampleName.toUpperCase()} dataset (causal_graph.dot)`);
        } else {
          // Generate default graph based on mutability
          const result = await api.generateDefaultDAG(session.session_id);
          setDAG(result);
          setGraphSource('Generated default graph (immutable → mutable → outcome)');
        }
        setGraphLoaded(true);
      } catch (err) {
        console.error('Failed to load initial graph:', err);
        // Fall back to empty DAG with all columns
        if (datasetInfo) {
          setDAG({
            nodes: datasetInfo.column_names,
            edges: [],
            is_acyclic: true,
            warnings: [],
          });
          setGraphSource('Empty graph (add edges manually)');
        }
        setGraphLoaded(true);
      } finally {
        setIsLoading(false);
      }
    };

    loadInitialGraph();
  }, [session, graphLoaded, datasetInfo, setDAG, setIsLoading]);

  // Handle DOT file upload
  const handleFileUpload = useCallback(async (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file || !session) return;

    setIsLoading(true);
    setError(null);

    try {
      const result = await api.uploadDAG(session.session_id, file);
      setDAG(result);
      setGraphSource(`Uploaded: ${file.name}`);
    } catch (err) {
      setError('Failed to parse DOT file. Please check the format.');
      console.error('DOT upload error:', err);
    } finally {
      setIsLoading(false);
      // Reset file input
      if (fileInputRef.current) {
        fileInputRef.current.value = '';
      }
    }
  }, [session, setDAG, setIsLoading, setError]);

  // Load sample dataset graph
  const handleLoadSampleGraph = useCallback(async () => {
    if (!session) return;
    const sampleName = getSampleDatasetName();
    if (!sampleName) return;

    setIsLoading(true);
    setError(null);

    try {
      const result = await api.loadSampleDAG(session.session_id, sampleName);
      setDAG(result);
      setGraphSource(`Loaded from ${sampleName.toUpperCase()} dataset (causal_graph.dot)`);
    } catch (err) {
      setError('Failed to load sample graph');
      console.error('Sample graph load error:', err);
    } finally {
      setIsLoading(false);
    }
  }, [session, setDAG, setIsLoading, setError]);

  // Generate default graph
  const handleGenerateDefault = useCallback(async () => {
    if (!session) return;

    setIsLoading(true);
    setError(null);

    try {
      const result = await api.generateDefaultDAG(session.session_id);
      setDAG(result);
      setGraphSource('Generated default graph (immutable → mutable → outcome)');
    } catch (err) {
      setError('Failed to generate default graph');
      console.error('Default graph generation error:', err);
    } finally {
      setIsLoading(false);
    }
  }, [session, setDAG, setIsLoading, setError]);

  const handleAddEdge = useCallback(
    (source: string, target: string) => {
      if (source === target) return;
      addEdge({ source, target });
    },
    [addEdge]
  );

  const handleRemoveEdge = useCallback(
    (source: string, target: string) => {
      removeEdge(source, target);
    },
    [removeEdge]
  );

  const handleSuggestDAG = useCallback(async () => {
    if (!session) return;

    setIsLoading(true);
    setError(null);

    try {
      const suggestion = await api.suggestDAG(session.session_id);
      setDAG({
        nodes: suggestion.nodes,
        edges: suggestion.edges,
        is_acyclic: true,
        warnings: [],
      });
    } catch (err) {
      setError('Failed to generate DAG suggestion');
      console.error('DAG suggestion error:', err);
    } finally {
      setIsLoading(false);
    }
  }, [session, setDAG, setIsLoading, setError]);

  const handleRunAnalysis = useCallback(async () => {
    if (!session || !dag) return;

    setIsLoading(true);
    setError(null);
    setWarnings([]);
    setExplanations([]);
    setSelectedExplanation(null);

    try {
      // First save the DAG
      const result = await api.saveDAG(session.session_id, dag.nodes, dag.edges);
      if (!result.is_acyclic) {
        setWarnings(result.warnings);
        setIsLoading(false);
        return;
      }

      // Save DAG as DOT file for the algorithm
      const sampleName = getSampleDatasetName();
      try {
        await api.saveDAGAsDot(session.session_id, sampleName || undefined);
        console.log('DAG saved as DOT file');
      } catch (dotErr) {
        console.warn('Could not save DAG as DOT file:', dotErr);
        // Continue anyway - this is not critical
      }

      // Now run the analysis
      const jobParams = {
        ...analysisParams,
        scenario: 'no_filter' as const,
      };
      const job = await api.createExDisJob(session.session_id, jobParams);
      setCurrentJob(job);

      // Navigate to explanations page to show results
      setCurrentStep('explanations');
    } catch (err) {
      setError('Failed to run analysis');
      console.error('Analysis error:', err);
    } finally {
      setIsLoading(false);
    }
  }, [session, dag, analysisParams, setCurrentStep, setIsLoading, setError, setCurrentJob, setExplanations, setSelectedExplanation]);

  return (
    <div className="space-y-6">
      {/* Help Panel */}
      <HelpPanel
        title="What is a Causal Graph (DAG)?"
        content="A Directed Acyclic Graph (DAG) represents causal relationships between variables. An arrow from A to B means 'A causes B'. This helps the algorithm understand which variables can influence the outcome and through what paths. You can skip this step if you're unsure - the algorithm will still work but may be less accurate."
        defaultOpen={false}
      />

      {/* Graph Source & Upload */}
      <div className="card">
        <h2 className="text-xl font-semibold text-gray-900 mb-4">Load Causal Graph</h2>

        {/* Current source indicator */}
        {graphSource && (
          <div className="mb-4 p-3 bg-blue-50 border border-blue-200 rounded-lg">
            <p className="text-sm text-blue-800">
              <strong>Current graph:</strong> {graphSource}
            </p>
          </div>
        )}

        <div className="flex flex-wrap gap-3 mb-4">
          {/* Upload DOT file */}
          <div>
            <input
              ref={fileInputRef}
              type="file"
              accept=".dot"
              onChange={handleFileUpload}
              className="hidden"
              id="dot-upload"
            />
            <label
              htmlFor="dot-upload"
              className="btn btn-outline text-sm cursor-pointer inline-flex items-center"
            >
              <svg className="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-8l-4-4m0 0L8 8m4-4v12" />
              </svg>
              Upload DOT File
            </label>
          </div>

          {/* Load sample graph (if applicable) */}
          {getSampleDatasetName() && (
            <button
              onClick={handleLoadSampleGraph}
              disabled={isLoading}
              className="btn btn-outline text-sm"
            >
              Load {getSampleDatasetName()?.toUpperCase()} Graph
            </button>
          )}

          {/* Generate default */}
          <button
            onClick={handleGenerateDefault}
            disabled={isLoading}
            className="btn btn-outline text-sm"
          >
            Generate Default
          </button>

          {/* Reset to empty */}
          <button onClick={resetDAG} className="btn btn-secondary text-sm">
            Clear All
          </button>
        </div>

        <p className="text-xs text-gray-500">
          Upload a causal graph in DOT format, load from sample dataset, or generate a default based on feature mutability.
        </p>
      </div>

      {/* Graph Editor */}
      <div className="card">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-xl font-semibold text-gray-900">Causal Graph Editor</h2>
          <div className="flex items-center space-x-2">
            <span className="text-sm text-gray-500">
              {dag?.edges.length || 0} edges
            </span>
          </div>
        </div>

        <div className="mb-4 p-3 bg-gray-50 rounded-lg text-sm text-gray-600">
          <p>
            <strong>Click a node</strong> then <strong>click another node</strong> to
            create an edge (causal relationship).
          </p>
          <p className="mt-1">
            <strong>Click an edge</strong> to remove it.
          </p>
          {/* Legend */}
          <div className="mt-3 pt-3 border-t border-gray-200 flex flex-wrap gap-4">
            <div className="flex items-center gap-2">
              <div className="w-4 h-4 rounded-full" style={{ backgroundColor: '#ef4444' }} />
              <span>Outcome</span>
            </div>
            <div className="flex items-center gap-2">
              <div className="w-4 h-4 rounded-full" style={{ backgroundColor: '#22c55e' }} />
              <span>Mutable</span>
            </div>
            <div className="flex items-center gap-2">
              <div className="w-4 h-4 rounded-full" style={{ backgroundColor: '#6b7280' }} />
              <span>Immutable</span>
            </div>
          </div>
        </div>

        {dag && (
          <CytoscapeGraph
            nodes={dag.nodes}
            edges={dag.edges}
            onAddEdge={handleAddEdge}
            onRemoveEdge={handleRemoveEdge}
            outcomeColumn={config?.outcome_column}
            features={config?.features}
          />
        )}

        {/* Warnings */}
        {warnings.length > 0 && (
          <div className="mt-4 p-4 bg-yellow-50 border border-yellow-200 rounded-lg">
            <h4 className="font-medium text-yellow-800 mb-2">Warnings</h4>
            <ul className="list-disc list-inside text-sm text-yellow-700">
              {warnings.map((w, idx) => (
                <li key={idx}>{w}</li>
              ))}
            </ul>
          </div>
        )}
      </div>

      {/* Edge List (Collapsible) */}
      <div className="card">
        <button
          onClick={() => setEdgesExpanded(!edgesExpanded)}
          className="w-full flex items-center justify-between text-left"
        >
          <h3 className="font-semibold text-gray-900">
            Current Edges ({dag?.edges.length || 0})
          </h3>
          <svg
            className={`w-5 h-5 text-gray-500 transition-transform ${edgesExpanded ? 'rotate-180' : ''}`}
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
          </svg>
        </button>
        {edgesExpanded && (
          <div className="mt-3">
            {dag && dag.edges.length > 0 ? (
              <div className="flex flex-wrap gap-2">
                {dag.edges.map((edge, idx) => (
                  <div
                    key={idx}
                    className="flex items-center space-x-2 bg-gray-100 px-3 py-1 rounded-full text-sm"
                  >
                    <span>{edge.source}</span>
                    <span className="text-gray-400">→</span>
                    <span>{edge.target}</span>
                    <button
                      onClick={() => handleRemoveEdge(edge.source, edge.target)}
                      className="text-red-500 hover:text-red-700 ml-1"
                    >
                      ×
                    </button>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-gray-500 text-sm">
                No edges defined. Add edges by clicking nodes or use "Suggest DAG".
              </p>
            )}
          </div>
        )}
      </div>

      {/* Navigation */}
      <div className="flex justify-between">
        <button
          onClick={() => setCurrentStep('features')}
          className="btn btn-secondary"
        >
          ← Back: Features
        </button>
        <button
          onClick={handleRunAnalysis}
          disabled={isLoading}
          className="btn btn-primary"
        >
          {isLoading ? 'Running Analysis...' : 'Run Analysis →'}
        </button>
      </div>
    </div>
  );
}
