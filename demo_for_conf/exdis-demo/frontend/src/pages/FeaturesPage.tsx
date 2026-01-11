import { useState, useEffect, useCallback, useMemo } from 'react';
import { useStore } from '../store/useStore';
import { api } from '../api/client';
import { HelpPanel } from '../components/HelpPanel';
import { Tooltip } from '../components/Tooltip';
import { GroupConditionBuilder } from '../components/GroupConditionBuilder';
import type { GroupDefinition, GroupDefinitionDefault } from '../types';

// Helper to create default group definition
const createDefaultGroup = (): GroupDefinition => ({
  is_all: false,
  conditions: [],
  logic: 'AND' as const,
});

// Helper to convert GroupDefinitionDefault to GroupDefinition
const convertDefaultToGroup = (
  defaultGroup: GroupDefinitionDefault | null | undefined
): GroupDefinition => {
  if (!defaultGroup) {
    return createDefaultGroup();
  }
  return {
    is_all: defaultGroup.is_all || false,
    conditions: defaultGroup.conditions.map(c => ({
      attribute: c.attribute,
      operator: c.operator as GroupDefinition['conditions'][0]['operator'],
      value: c.value,
    })),
    logic: (defaultGroup.logic || 'AND') as 'AND' | 'OR',
  };
};

// Helper to create friendly group names from conditions
// Uses "thinking" approach to generate natural language names
const getFriendlyGroupName = (group: GroupDefinition | null | undefined): string => {
  if (!group) return 'Not defined';
  if (group.is_all) return 'Everyone';
  if (!group.conditions || group.conditions.length === 0) return 'Not defined';

  const friendlyConditions = group.conditions.map(c => {
    const attr = String(c.attribute).toLowerCase();
    const val = String(c.value);
    const op = c.operator;

    // Handle common demographic attributes with natural language
    if (attr === 'sex' || attr === 'gender') {
      if (op === '=' || op === '==') {
        if (val.toLowerCase() === 'male' || val === '1' || val.toLowerCase() === 'm') return 'Males';
        if (val.toLowerCase() === 'female' || val === '0' || val.toLowerCase() === 'f') return 'Females';
        return val;
      }
      if (op === '!=' || op === '<>') {
        if (val.toLowerCase() === 'male' || val === '1' || val.toLowerCase() === 'm') return 'non-Males';
        if (val.toLowerCase() === 'female' || val === '0' || val.toLowerCase() === 'f') return 'non-Females';
        return `not ${val}`;
      }
    }

    if (attr === 'race' || attr === 'ethnicity') {
      if (op === '=' || op === '==') return val;
      if (op === '!=' || op === '<>') return `non-${val}`;
    }

    if (attr === 'age' || attr.includes('age')) {
      if (op === '>') return `Age over ${val}`;
      if (op === '>=') return `Age ${val}+`;
      if (op === '<') return `Age under ${val}`;
      if (op === '<=') return `Age up to ${val}`;
      if (op === '=' || op === '==') return `Age ${val}`;
    }

    if (attr.includes('education') || attr.includes('degree')) {
      if (op === '=' || op === '==') return `${val} educated`;
      if (op === '!=' || op === '<>') return `non-${val} educated`;
    }

    if (attr.includes('employ') || attr.includes('work') || attr.includes('job')) {
      if (op === '=' || op === '==') {
        if (val.toLowerCase() === 'yes' || val === '1') return 'Employed';
        if (val.toLowerCase() === 'no' || val === '0') return 'Unemployed';
        return val;
      }
    }

    // Default: create a readable format
    if (op === '=' || op === '==') return `${c.attribute}: ${val}`;
    if (op === '!=' || op === '<>') return `${c.attribute} not ${val}`;
    if (op === '>') return `${c.attribute} > ${val}`;
    if (op === '>=') return `${c.attribute} >= ${val}`;
    if (op === '<') return `${c.attribute} < ${val}`;
    if (op === '<=') return `${c.attribute} <= ${val}`;

    return `${c.attribute} ${op} ${val}`;
  });

  const connector = group.logic === 'OR' ? ' or ' : ' and ';
  return friendlyConditions.join(connector);
};

// Check if a row matches a group definition
const rowMatchesGroup = (
  row: Record<string, unknown>,
  group: GroupDefinition
): boolean => {
  if (group.is_all) return true;
  if (group.conditions.length === 0) return false;

  const results = group.conditions.map((condition) => {
    const value = row[condition.attribute];
    const condValue = condition.value;

    if (value === undefined || value === null) return false;

    const strValue = String(value).toLowerCase();
    const strCondValue = String(condValue).toLowerCase();

    switch (condition.operator) {
      case '=':
        return strValue === strCondValue;
      case '!=':
        return strValue !== strCondValue;
      case 'contains':
        return strValue.includes(strCondValue);
      case 'not contains':
        return !strValue.includes(strCondValue);
      case '>':
        return Number(value) > Number(condValue);
      case '<':
        return Number(value) < Number(condValue);
      case '>=':
        return Number(value) >= Number(condValue);
      case '<=':
        return Number(value) <= Number(condValue);
      default:
        return false;
    }
  });

  if (group.logic === 'AND') {
    return results.every(Boolean);
  } else {
    return results.some(Boolean);
  }
};

export function FeaturesPage() {
  const {
    session,
    datasetId,
    datasetInfo,
    datasetPreview,
    datasetDefaults,
    config,
    setConfig,
    featureConfigs,
    toggleFeatureMutability,
    setCurrentStep,
    setIsLoading,
    setError,
    isLoading,
    analysisParams,
    setAnalysisParams,
    swapGroups,
  } = useStore();

  // Initialize outcome from defaults or existing config
  const [outcomeColumn, setOutcomeColumn] = useState(
    config?.outcome_column || datasetDefaults?.outcome || ''
  );

  // Initialize group definitions
  const [groupA, setGroupA] = useState<GroupDefinition>(
    config?.group_a || convertDefaultToGroup(datasetDefaults?.group_a)
  );
  const [groupB, setGroupB] = useState<GroupDefinition>(
    config?.group_b || convertDefaultToGroup(datasetDefaults?.group_b)
  );

  // Column selection for preview
  const [selectedColumns, setSelectedColumns] = useState<string[]>([]);
  const [columnSelectorOpen, setColumnSelectorOpen] = useState(false);

  // Initialize and update selected columns when dataset or outcome changes
  useEffect(() => {
    if (datasetInfo) {
      let cols = datasetInfo.column_names.slice(0, 7);
      if (outcomeColumn) {
        cols = cols.filter(c => c !== outcomeColumn);
        cols = [outcomeColumn, ...cols].slice(0, 7);
      }
      setSelectedColumns(cols);
    }
  }, [datasetInfo, outcomeColumn]);

  // Update form when datasetDefaults change
  useEffect(() => {
    if (datasetDefaults && !config?.is_complete) {
      if (datasetDefaults.outcome) setOutcomeColumn(datasetDefaults.outcome);
      if (datasetDefaults.group_a) {
        setGroupA(convertDefaultToGroup(datasetDefaults.group_a));
      }
      if (datasetDefaults.group_b) {
        setGroupB(convertDefaultToGroup(datasetDefaults.group_b));
      }
    }
  }, [datasetDefaults, config?.is_complete]);

  // Calculate row colors based on group membership
  const rowColors = useMemo(() => {
    if (!datasetPreview || datasetPreview.length === 0) return [];

    return datasetPreview.map((row) => {
      const inA = rowMatchesGroup(row, groupA);
      const inB = rowMatchesGroup(row, groupB);

      if (inA && inB) return 'both';
      if (inA) return 'groupA';
      if (inB) return 'groupB';
      return 'none';
    });
  }, [datasetPreview, groupA, groupB]);

  // Count rows in each group
  const groupCounts = useMemo(() => {
    const counts = { groupA: 0, groupB: 0, both: 0, none: 0 };
    rowColors.forEach((color) => {
      counts[color as keyof typeof counts]++;
    });
    return counts;
  }, [rowColors]);

  const handleSaveConfig = useCallback(async () => {
    if (!session || !outcomeColumn) {
      setError('Please select an outcome variable');
      return;
    }

    const groupAValid = groupA.is_all || groupA.conditions.length > 0;
    const groupBValid = groupB.is_all || groupB.conditions.length > 0;

    if (!groupAValid || !groupBValid) {
      setError('Please define both groups (either "ALL" or at least one condition each)');
      return;
    }

    setIsLoading(true);
    setError(null);

    try {
      const result = await api.saveConfig(session.session_id, {
        outcome_column: outcomeColumn,
        group_a: groupA,
        group_b: groupB,
        features: featureConfigs,
      });
      setConfig(result);
      setCurrentStep('graph');
    } catch (err) {
      setError('Failed to save configuration');
      console.error('Config save error:', err);
    } finally {
      setIsLoading(false);
    }
  }, [session, outcomeColumn, groupA, groupB, featureConfigs, setConfig, setCurrentStep, setIsLoading, setError]);

  // Validation
  const groupAValid = groupA.is_all || groupA.conditions.some((c) => c.attribute && c.value);
  const groupBValid = groupB.is_all || groupB.conditions.some((c) => c.attribute && c.value);
  const isConfigValid = outcomeColumn && groupAValid && groupBValid;

  // Handle swapping groups locally
  const handleSwapGroups = useCallback(() => {
    const tempA = groupA;
    setGroupA(groupB);
    setGroupB(tempA);
  }, [groupA, groupB]);

  // Get columns used in groups
  const getGroupColumns = (group: GroupDefinition): string[] => {
    if (group.is_all) return [];
    return group.conditions.map((c) => c.attribute).filter(Boolean);
  };
  const groupColumns = [...getGroupColumns(groupA), ...getGroupColumns(groupB)];

  // Get row background color class
  const getRowBgClass = (colorType: string): string => {
    switch (colorType) {
      case 'groupA':
        return 'bg-green-100';
      case 'groupB':
        return 'bg-purple-100';
      case 'both':
        return 'bg-yellow-100';
      default:
        return '';
    }
  };

  return (
    <div className="space-y-4">
      {/* Help Panel */}
      <HelpPanel
        title="How to configure features?"
        content="Define which column represents your outcome (e.g., salary, approval rate) and the groups you want to compare. Each group can be defined by multiple conditions (e.g., Gender=Female AND Age>30) or you can select 'ALL' to include the entire dataset. Mark features as 'immutable' if they cannot be changed as interventions (like age, race) or 'mutable' if they can be targeted for change (like education, job type)."
        defaultOpen={false}
      />

      {/* Two-column layout */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* LEFT SIDE - Configuration */}
        <div className="space-y-3">
          {/* Outcome Configuration */}
          <div className="card p-3">
            <h2 className="text-sm font-semibold text-gray-900 mb-2">
              1. Outcome Variable
            </h2>
            <select
              value={outcomeColumn}
              onChange={(e) => setOutcomeColumn(e.target.value)}
              className="select w-full text-sm"
            >
              <option value="">Select outcome column...</option>
              {datasetInfo?.numeric_columns?.map((col) => (
                <option key={col} value={col}>
                  {col}
                </option>
              ))}
            </select>
          </div>

          {/* Group Definitions */}
          <div className="card p-3">
            <h2 className="text-sm font-semibold text-gray-900 mb-2">
              2. Define Groups
            </h2>
            <div className="space-y-2">
              <GroupConditionBuilder
                label="Group A"
                group={groupA}
                onChange={setGroupA}
                datasetId={datasetId}
                datasetInfo={datasetInfo}
                excludeColumns={['group1', 'group2', outcomeColumn]}
              />
              <GroupConditionBuilder
                label="Group B"
                group={groupB}
                onChange={setGroupB}
                datasetId={datasetId}
                datasetInfo={datasetInfo}
                excludeColumns={['group1', 'group2', outcomeColumn]}
              />
            </div>
          </div>

          {/* Feature Mutability */}
          <div className="card p-3">
            <h2 className="text-sm font-semibold text-gray-900 mb-1">
              3. Feature Mutability
            </h2>
            <p className="text-xs text-gray-500 mb-2">
              <span className="text-blue-600">🔧</span> = can change, <span className="text-gray-500">🔒</span> = cannot change
            </p>
            <div className="flex flex-wrap gap-1 max-h-24 overflow-y-auto">
              {featureConfigs
                .filter((f) => {
                  if (f.name === outcomeColumn) return false;
                  if (groupColumns.includes(f.name)) return false;
                  if (f.name === 'group1' || f.name === 'group2') return false;
                  return true;
                })
                .map((feature) => (
                  <button
                    key={feature.name}
                    onClick={() => toggleFeatureMutability(feature.name)}
                    className={`px-1.5 py-0.5 rounded text-xs font-medium transition-colors border ${
                      feature.mutability === 'mutable'
                        ? 'bg-blue-50 text-blue-700 border-blue-200 hover:bg-blue-100'
                        : 'bg-gray-50 text-gray-600 border-gray-200 hover:bg-gray-100'
                    }`}
                  >
                    {feature.mutability === 'mutable' ? '🔧' : '🔒'} {feature.name}
                  </button>
                ))}
            </div>
          </div>

          {/* Analysis Parameters */}
          <div className="card p-3">
            <h2 className="text-sm font-semibold text-gray-900 mb-2">
              4. Analysis Parameters
            </h2>
            <div className="space-y-2">
              {/* Top-K Results */}
              <div className="flex items-center gap-2">
                <label className="text-xs text-gray-600 w-20">Top-K</label>
                <input
                  type="range"
                  min={1}
                  max={20}
                  step={1}
                  value={analysisParams.k}
                  onChange={(e) => setAnalysisParams({ k: parseInt(e.target.value) })}
                  className="flex-1 h-1.5 bg-gray-200 rounded-lg appearance-none cursor-pointer accent-primary-600"
                />
                <span className="px-2 py-0.5 bg-primary-100 text-primary-700 rounded text-xs font-medium w-8 text-center">
                  {analysisParams.k}
                </span>
              </div>

              {/* Min Support */}
              <div className="flex items-center gap-2">
                <label className="text-xs text-gray-600 w-20">Min Support</label>
                <input
                  type="range"
                  min={0}
                  max={1}
                  step={0.01}
                  value={analysisParams.threshold_support}
                  onChange={(e) => setAnalysisParams({ threshold_support: parseFloat(e.target.value) })}
                  className="flex-1 h-1.5 bg-gray-200 rounded-lg appearance-none cursor-pointer accent-primary-600"
                />
                <span className="px-2 py-0.5 bg-primary-100 text-primary-700 rounded text-xs font-medium w-12 text-center">
                  {(analysisParams.threshold_support * 100).toFixed(0)}%
                </span>
              </div>

              {/* Max Jaccard */}
              <div className="flex items-center gap-2">
                <label className="text-xs text-gray-600 w-20">Max Jaccard</label>
                <input
                  type="range"
                  min={0}
                  max={1}
                  step={0.05}
                  value={analysisParams.jaccard_threshold}
                  onChange={(e) => setAnalysisParams({ jaccard_threshold: parseFloat(e.target.value) })}
                  className="flex-1 h-1.5 bg-gray-200 rounded-lg appearance-none cursor-pointer accent-primary-600"
                />
                <span className="px-2 py-0.5 bg-primary-100 text-primary-700 rounded text-xs font-medium w-12 text-center">
                  {(analysisParams.jaccard_threshold * 100).toFixed(0)}%
                </span>
              </div>
            </div>
          </div>

          {/* Comparison Direction */}
          <div className="card p-3">
            <h2 className="text-sm font-semibold text-gray-900 mb-2">
              5. Comparison Direction
            </h2>
            <div className="flex items-center gap-2">
              {/* Group A */}
              <div className="flex-1 p-2 bg-green-50 border border-green-200 rounded-lg">
                <div className="text-xs text-green-800 font-semibold">
                  {getFriendlyGroupName(groupA)}
                </div>
              </div>

              {/* Direction indicator and swap button */}
              <div className="flex flex-col items-center">
                <div className="text-lg font-bold text-gray-500">&gt;</div>
                <button
                  onClick={handleSwapGroups}
                  className="px-3 py-1 text-xs font-medium text-white bg-primary-600 hover:bg-primary-700 rounded-lg shadow-sm transition-colors"
                >
                  ⇄ Swap
                </button>
              </div>

              {/* Group B */}
              <div className="flex-1 p-2 bg-purple-50 border border-purple-200 rounded-lg">
                <div className="text-xs text-purple-800 font-semibold">
                  {getFriendlyGroupName(groupB)}
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* RIGHT SIDE - Data Preview */}
        <div className="space-y-4">
          {/* Legend */}
          <div className="flex flex-wrap items-center gap-4 p-3 bg-gray-50 rounded-lg">
            <span className="text-sm font-medium text-gray-700">Legend:</span>
            <div className="flex items-center gap-1.5">
              <div className="w-3 h-3 rounded bg-green-100 border border-green-300"></div>
              <span className="text-xs text-gray-600">Group A ({groupCounts.groupA})</span>
            </div>
            <div className="flex items-center gap-1.5">
              <div className="w-3 h-3 rounded bg-purple-100 border border-purple-300"></div>
              <span className="text-xs text-gray-600">Group B ({groupCounts.groupB})</span>
            </div>
            <div className="flex items-center gap-1.5">
              <div className="w-3 h-3 rounded bg-yellow-100 border border-yellow-300"></div>
              <span className="text-xs text-gray-600">Both ({groupCounts.both})</span>
            </div>
            <div className="flex items-center gap-1.5">
              <div className="w-3 h-3 rounded bg-white border border-gray-300"></div>
              <span className="text-xs text-gray-600">Neither ({groupCounts.none})</span>
            </div>
          </div>

          {/* Sample Data Preview */}
          {datasetPreview && datasetPreview.length > 0 && (
            <div className="border border-gray-200 rounded-lg overflow-hidden bg-white">
              <div className="px-3 py-2 bg-gray-50 border-b flex items-center justify-between gap-2">
                <div className="text-sm font-medium text-gray-700">
                  Sample Data Preview
                  {outcomeColumn && (
                    <span className="ml-2 text-xs text-blue-600">
                      (★ = outcome column)
                    </span>
                  )}
                </div>
                {/* Column Selector */}
                <div className="relative">
                  <div className="flex items-center gap-1">
                    <span className="text-xs text-gray-500">{selectedColumns.length} cols</span>
                    <button
                      type="button"
                      onClick={() => setColumnSelectorOpen(!columnSelectorOpen)}
                      className="px-2 py-1 text-xs bg-white border border-gray-300 rounded hover:bg-gray-50"
                    >
                      Select Columns {columnSelectorOpen ? '▴' : '▾'}
                    </button>
                  </div>
                  {columnSelectorOpen && (
                    <>
                      <div
                        className="fixed inset-0 z-40"
                        onClick={() => setColumnSelectorOpen(false)}
                      />
                      <div className="absolute right-0 top-full mt-1 bg-white border border-gray-200 rounded-lg shadow-lg z-50 w-56 max-h-64 overflow-y-auto">
                        <div className="sticky top-0 bg-gray-50 px-3 py-1.5 border-b text-xs text-gray-500 flex justify-between">
                          <span>Select columns to display</span>
                          <button
                            onClick={() => {
                              if (datasetInfo) {
                                setSelectedColumns(datasetInfo.column_names.slice(0, 7));
                              }
                            }}
                            className="text-blue-600 hover:underline"
                          >
                            Reset
                          </button>
                        </div>
                        {datasetInfo?.column_names.map((col) => (
                          <label
                            key={col}
                            className="flex items-center px-3 py-1.5 hover:bg-gray-50 cursor-pointer text-xs"
                          >
                            <input
                              type="checkbox"
                              checked={selectedColumns.includes(col)}
                              onChange={(e) => {
                                if (e.target.checked) {
                                  setSelectedColumns([...selectedColumns, col]);
                                } else if (selectedColumns.length > 1) {
                                  setSelectedColumns(selectedColumns.filter(c => c !== col));
                                }
                              }}
                              className="mr-2"
                            />
                            <span className={col === outcomeColumn ? 'text-blue-600 font-medium' : ''}>
                              {col === outcomeColumn && '★ '}
                              {col.length > 25 ? col.slice(0, 25) + '...' : col}
                            </span>
                          </label>
                        ))}
                      </div>
                    </>
                  )}
                </div>
              </div>
              <div className="overflow-x-auto" style={{ maxHeight: 'calc(100vh - 400px)', minHeight: '300px' }}>
                <table className="min-w-full divide-y divide-gray-200 text-xs">
                  <thead className="bg-gray-50 sticky top-0">
                    <tr>
                      {selectedColumns.map((col) => (
                        <th
                          key={col}
                          className={`px-2 py-2 text-left text-xs font-medium uppercase tracking-wider ${
                            col === outcomeColumn
                              ? 'bg-blue-100 text-blue-800'
                              : 'text-gray-500'
                          }`}
                        >
                          {col === outcomeColumn && <span className="mr-1">★</span>}
                          {col.length > 15 ? col.slice(0, 15) + '...' : col}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="bg-white divide-y divide-gray-200">
                    {datasetPreview.map((row, idx) => (
                      <tr key={idx} className={getRowBgClass(rowColors[idx])}>
                        {selectedColumns.map((col) => (
                          <td
                            key={col}
                            className={`px-2 py-1.5 whitespace-nowrap ${
                              col === outcomeColumn ? 'font-semibold text-blue-700' : 'text-gray-900'
                            }`}
                          >
                            {row[col] !== undefined && row[col] !== null
                              ? String(row[col]).slice(0, 25)
                              : '-'}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <div className="px-3 py-2 bg-gray-50 text-xs text-gray-500 border-t">
                Showing {datasetPreview.length} sample rows
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Navigation */}
      <div className="flex justify-between pt-4">
        <button
          onClick={() => setCurrentStep('welcome')}
          className="btn btn-secondary"
        >
          ← Back
        </button>
        <button
          onClick={handleSaveConfig}
          disabled={!isConfigValid || isLoading}
          className="btn btn-primary"
        >
          {isLoading ? 'Saving...' : 'Next: Causal Graph →'}
        </button>
      </div>
    </div>
  );
}
