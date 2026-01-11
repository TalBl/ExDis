import { useState, useCallback, useEffect, useRef } from 'react';
import { useStore } from '../store/useStore';
import { api } from '../api/client';
import { HelpPanel } from '../components/HelpPanel';
import type {
  ExplanationSummary,
  ExplanationDetail,
  SimulationResult,
  SubpopulationCondition,
} from '../types';

// Helper to detect if dataset uses percentages (like MEPS) vs currency (like SO)
const isPercentageDataset = (datasetName?: string): boolean => {
  if (!datasetName) return false;
  const name = datasetName.toLowerCase();
  return name.includes('meps') || name.includes('medical');
};

// Format value based on dataset type (% for MEPS, $ for SO)
const formatValue = (value: number, datasetName?: string): string => {
  if (isPercentageDataset(datasetName)) {
    return `${value.toFixed(1)}%`;
  }
  return `$${value.toLocaleString()}`;
};

// Format disparity value (difference)
const formatDisparity = (value: number, datasetName?: string): string => {
  if (isPercentageDataset(datasetName)) {
    return `${value.toFixed(1)}%`;
  }
  return `$${value.toLocaleString()}`;
};

// Component to highlight subpopulation and treatment in explanation text
function HighlightedExplanation({
  text,
  subpopulationStr,
  treatmentStr,
}: {
  text: string;
  subpopulationStr?: string;
  treatmentStr?: string;
}) {
  if (!text) return null;

  // Find and highlight the subpopulation and treatment in the text
  let parts: (string | JSX.Element)[] = [text];

  // Highlight subpopulation (blue background)
  if (subpopulationStr && text.includes(subpopulationStr)) {
    const newParts: (string | JSX.Element)[] = [];
    parts.forEach((part, idx) => {
      if (typeof part === 'string') {
        const splitParts = part.split(subpopulationStr);
        splitParts.forEach((sp, spIdx) => {
          if (spIdx > 0) {
            newParts.push(
              <span
                key={`subpop-${idx}-${spIdx}`}
                className="bg-blue-100 text-blue-800 px-1 rounded font-medium"
                title="Subpopulation"
              >
                {subpopulationStr}
              </span>
            );
          }
          if (sp) newParts.push(sp);
        });
      } else {
        newParts.push(part);
      }
    });
    parts = newParts;
  }

  // Highlight treatment (green background)
  if (treatmentStr && text.includes(treatmentStr)) {
    const newParts: (string | JSX.Element)[] = [];
    parts.forEach((part, idx) => {
      if (typeof part === 'string') {
        const splitParts = part.split(treatmentStr);
        splitParts.forEach((sp, spIdx) => {
          if (spIdx > 0) {
            newParts.push(
              <span
                key={`treatment-${idx}-${spIdx}`}
                className="bg-green-100 text-green-800 px-1 rounded font-medium"
                title="Treatment"
              >
                {treatmentStr}
              </span>
            );
          }
          if (sp) newParts.push(sp);
        });
      } else {
        newParts.push(part);
      }
    });
    parts = newParts;
  }

  return <span>{parts}</span>;
}


// Type for attribute options from API
interface AttributeOptions {
  attributes: Record<string, (string | number)[]>;
  treatments: Record<string, (string | number)[]>;
}

// Editable Conditions Panel for modifying subpopulation and treatment
function EditableConditionsPanel({
  conditions,
  treatments,
  onConditionsChange,
  onTreatmentChange,
}: {
  conditions: SubpopulationCondition[];
  treatments: { attribute: string; value: unknown }[];
  onConditionsChange: (conditions: SubpopulationCondition[]) => void;
  onTreatmentChange: (treatment: { attribute: string; value: unknown }) => void;
}) {
  // Ensure conditions and treatments are arrays
  const safeConditions = Array.isArray(conditions) ? conditions : [];
  const safeTreatments = Array.isArray(treatments) ? treatments : [];

  const [isEditing, setIsEditing] = useState(false);
  const [editedConditions, setEditedConditions] = useState(safeConditions);
  const [editedTreatment, setEditedTreatment] = useState(
    safeTreatments.length > 0 ? safeTreatments[0] : null
  );
  const [attributeOptions, setAttributeOptions] = useState<AttributeOptions | null>(null);

  // Fetch attribute options on mount
  useEffect(() => {
    api.getAttributeOptions('meps')
      .then(setAttributeOptions)
      .catch(console.error);
  }, []);

  // Reset when conditions change
  useEffect(() => {
    const newConditions = Array.isArray(conditions) ? conditions : [];
    const newTreatments = Array.isArray(treatments) ? treatments : [];
    setEditedConditions(newConditions);
    setEditedTreatment(newTreatments.length > 0 ? newTreatments[0] : null);
  }, [conditions, treatments]);

  const handleConditionChange = (
    index: number,
    field: 'attribute' | 'value',
    newValue: unknown
  ) => {
    const updated = [...editedConditions];
    if (field === 'attribute') {
      // When attribute changes, reset value to first available option
      const values = attributeOptions?.attributes[newValue as string];
      updated[index] = {
        ...updated[index],
        attribute: newValue as string,
        value: values?.[0] ?? '',
      };
    } else {
      updated[index] = { ...updated[index], [field]: newValue };
    }
    setEditedConditions(updated);
  };

  const handleRemoveCondition = (index: number) => {
    const updated = editedConditions.filter((_, i) => i !== index);
    setEditedConditions(updated);
  };

  const handleAddCondition = () => {
    const availableAttrs = Object.keys(attributeOptions?.attributes || {});
    if (availableAttrs.length === 0) return; // Can't add if no attributes available
    // Find an attribute not already in conditions
    const usedAttrs = editedConditions.map((c) => c.attribute);
    const newAttr = availableAttrs.find((a) => !usedAttrs.includes(a)) || availableAttrs[0];
    if (!newAttr) return; // Safety check
    const values = attributeOptions?.attributes[newAttr] || [];
    setEditedConditions([
      ...editedConditions,
      { attribute: newAttr, operator: '=', value: values[0] ?? '' },
    ]);
  };

  const handleTreatmentAttrChange = (newAttr: string) => {
    const values = attributeOptions?.treatments[newAttr] || [];
    setEditedTreatment({ attribute: newAttr, value: values[0] ?? '' });
  };

  const handleApplyChanges = () => {
    onConditionsChange(editedConditions);
    if (editedTreatment) {
      onTreatmentChange(editedTreatment);
    }
    setIsEditing(false);
  };

  const availableAttributes = Object.keys(attributeOptions?.attributes || {});
  const availableTreatments = Object.keys(attributeOptions?.treatments || {});

  if (!isEditing) {
    return (
      <div className="border border-dashed border-gray-300 rounded-lg p-4">
        <div className="flex items-center justify-between mb-2">
          <h4 className="font-semibold text-gray-700 text-sm">
            Customize Explanation
          </h4>
          <button
            onClick={() => setIsEditing(true)}
            className="text-sm text-primary-600 hover:text-primary-700 font-medium"
          >
            Edit Conditions →
          </button>
        </div>
        <p className="text-xs text-gray-500">
          Click to modify the subpopulation conditions or treatment to explore different scenarios.
        </p>
      </div>
    );
  }

  return (
    <div className="border-2 border-primary-200 bg-primary-50 rounded-lg p-4">
      <h4 className="font-semibold text-gray-900 mb-4">
        Edit Explanation Conditions
      </h4>

      {/* Subpopulation Conditions */}
      <div className="mb-4">
        <div className="flex items-center justify-between mb-2">
          <h5 className="text-sm font-medium text-gray-700 flex items-center gap-2">
            <span className="w-3 h-3 rounded bg-blue-500"></span>
            Subpopulation Conditions
          </h5>
          <button
            onClick={handleAddCondition}
            className="text-xs text-primary-600 hover:text-primary-700 font-medium flex items-center gap-1"
          >
            <span className="text-lg leading-none">+</span> Add Condition
          </button>
        </div>
        <div className="space-y-2">
          {editedConditions.map((cond, idx) => {
            const attrValues = attributeOptions?.attributes[cond.attribute] || [];
            // Include current attribute in the list even if not in options
            const attrOptions = availableAttributes.length > 0
              ? (availableAttributes.includes(cond.attribute)
                  ? availableAttributes
                  : [cond.attribute, ...availableAttributes])
              : [cond.attribute];
            // Include current value in the list even if not in options
            const valueOptions = attrValues.length > 0
              ? (attrValues.map(String).includes(String(cond.value))
                  ? attrValues
                  : [cond.value, ...attrValues])
              : [cond.value]; // Always include current value

            return (
              <div key={idx} className="flex items-center gap-2 bg-white p-2 rounded border">
                {/* Attribute dropdown */}
                <select
                  value={cond.attribute}
                  onChange={(e) => handleConditionChange(idx, 'attribute', e.target.value)}
                  className="flex-1 text-sm border-gray-300 rounded px-2 py-1 bg-white"
                >
                  {attrOptions.map((attr) => (
                    <option key={attr} value={attr}>
                      {attr}
                    </option>
                  ))}
                </select>
                <span className="text-gray-500">=</span>
                {/* Value dropdown if categorical, otherwise text input */}
                {valueOptions.length > 0 ? (
                  <select
                    value={String(cond.value)}
                    onChange={(e) => handleConditionChange(idx, 'value', e.target.value)}
                    className="flex-1 text-sm border-gray-300 rounded px-2 py-1 bg-white"
                  >
                    {valueOptions.map((val) => (
                      <option key={String(val)} value={String(val)}>
                        {String(val)}
                      </option>
                    ))}
                  </select>
                ) : (
                  <input
                    type="text"
                    value={String(cond.value)}
                    onChange={(e) => handleConditionChange(idx, 'value', e.target.value)}
                    className="flex-1 text-sm border-gray-300 rounded px-2 py-1"
                    placeholder="Value"
                  />
                )}
                <button
                  onClick={() => handleRemoveCondition(idx)}
                  className="text-red-500 hover:text-red-700 px-2 text-lg font-bold"
                  title="Remove condition"
                >
                  ×
                </button>
              </div>
            );
          })}
          {editedConditions.length === 0 && (
            <p className="text-sm text-gray-400 italic">No conditions. Click "Add Condition" to add one.</p>
          )}
        </div>
      </div>

      {/* Treatment */}
      <div className="mb-4">
        <h5 className="text-sm font-medium text-gray-700 mb-2 flex items-center gap-2">
          <span className="w-3 h-3 rounded bg-green-500"></span>
          Treatment
        </h5>
        {editedTreatment && (() => {
          // Include current treatment attribute even if not in options
          const treatmentAttrOptions = availableTreatments.length > 0
            ? (availableTreatments.includes(editedTreatment.attribute)
                ? availableTreatments
                : [editedTreatment.attribute, ...availableTreatments])
            : [editedTreatment.attribute];
          // Include current treatment value even if not in options
          const treatmentValues = attributeOptions?.treatments[editedTreatment.attribute] || [];
          const treatmentValueOptions = treatmentValues.length > 0
            ? (treatmentValues.map(String).includes(String(editedTreatment.value))
                ? treatmentValues
                : [editedTreatment.value, ...treatmentValues])
            : [editedTreatment.value];

          return (
            <div className="flex items-center gap-2 bg-white p-2 rounded border">
              {/* Treatment attribute dropdown */}
              <select
                value={editedTreatment.attribute}
                onChange={(e) => handleTreatmentAttrChange(e.target.value)}
                className="flex-1 text-sm border-gray-300 rounded px-2 py-1 bg-white"
              >
                {treatmentAttrOptions.map((attr) => (
                  <option key={attr} value={attr}>
                    {attr}
                  </option>
                ))}
              </select>
              <span className="text-gray-500">→</span>
              {/* Treatment value dropdown */}
              <select
                value={String(editedTreatment.value)}
                onChange={(e) =>
                  setEditedTreatment({ ...editedTreatment, value: e.target.value })
                }
                className="flex-1 text-sm border-gray-300 rounded px-2 py-1 bg-white"
              >
                {treatmentValueOptions.map((val) => (
                  <option key={String(val)} value={String(val)}>
                    {String(val)}
                  </option>
                ))}
              </select>
            </div>
          );
        })()}
      </div>

      {/* Action Buttons */}
      <div className="flex items-center justify-end gap-2">
        <button
          onClick={() => {
            setEditedConditions(conditions);
            setEditedTreatment(treatments.length > 0 ? treatments[0] : null);
            setIsEditing(false);
          }}
          className="text-sm text-gray-600 hover:text-gray-800 px-3 py-1"
        >
          Cancel
        </button>
        <button
          onClick={handleApplyChanges}
          className="text-sm bg-primary-600 text-white px-4 py-1 rounded hover:bg-primary-700"
        >
          Apply Changes
        </button>
      </div>
    </div>
  );
}


// Disparity Bar Chart Component
function DisparityChart({ data, datasetName, groupAName, groupBName, outcomeColumn }: { data: ExplanationDetail['disparity_data']; datasetName?: string; groupAName?: string; groupBName?: string; outcomeColumn?: string }) {
  // Safety checks for undefined values
  if (!data) return null;

  const globalA = data.global_group_a ?? 0;
  const globalB = data.global_group_b ?? 0;
  const localA = data.local_group_a ?? 0;
  const localB = data.local_group_b ?? 0;
  const globalDisp = data.global_disparity ?? 0;
  const localDisp = data.local_disparity ?? 0;

  const maxValue = Math.max(globalA, globalB, localA, localB);
  const scale = maxValue > 0 ? 100 / maxValue : 1;

  const labelA = groupAName || 'Group A';
  const labelB = groupBName || 'Group B';
  const outcomeLabel = outcomeColumn ? `${outcomeColumn} Average` : 'Outcome Average';

  return (
    <div className="space-y-4">
      <div>
        <div className="flex items-center justify-between mb-2">
          <h4 className="text-sm font-medium text-gray-700">Global (All Data)</h4>
          <span className="text-xs font-medium text-primary-600 bg-primary-50 px-2 py-0.5 rounded">{outcomeLabel}</span>
        </div>
        <div className="space-y-2">
          <div className="flex items-center">
            <span className="w-24 text-sm text-gray-600 truncate" title={labelA}>{labelA}</span>
            <div className="flex-1 bg-gray-100 rounded-full h-4 overflow-hidden">
              <div
                className="bg-blue-500 h-full rounded-full transition-all"
                style={{ width: `${globalA * scale}%` }}
              />
            </div>
            <span className="w-24 text-right text-sm font-medium">
              {formatValue(globalA, datasetName)}
            </span>
          </div>
          <div className="flex items-center">
            <span className="w-24 text-sm text-gray-600 truncate" title={labelB}>{labelB}</span>
            <div className="flex-1 bg-gray-100 rounded-full h-4 overflow-hidden">
              <div
                className="bg-green-500 h-full rounded-full transition-all"
                style={{ width: `${globalB * scale}%` }}
              />
            </div>
            <span className="w-24 text-right text-sm font-medium">
              {formatValue(globalB, datasetName)}
            </span>
          </div>
        </div>
        <p className="text-xs text-gray-500 mt-1">
          Disparity: {formatDisparity(globalDisp, datasetName)}
        </p>
      </div>

      <div>
        <div className="flex items-center justify-between mb-2">
          <h4 className="text-sm font-medium text-gray-700">Local (Subpopulation)</h4>
          <span className="text-xs font-medium text-primary-600 bg-primary-50 px-2 py-0.5 rounded">{outcomeLabel}</span>
        </div>
        <div className="space-y-2">
          <div className="flex items-center">
            <span className="w-24 text-sm text-gray-600 truncate" title={labelA}>{labelA}</span>
            <div className="flex-1 bg-gray-100 rounded-full h-4 overflow-hidden">
              <div
                className="bg-blue-600 h-full rounded-full transition-all"
                style={{ width: `${localA * scale}%` }}
              />
            </div>
            <span className="w-24 text-right text-sm font-medium">
              {formatValue(localA, datasetName)}
            </span>
          </div>
          <div className="flex items-center">
            <span className="w-24 text-sm text-gray-600 truncate" title={labelB}>{labelB}</span>
            <div className="flex-1 bg-gray-100 rounded-full h-4 overflow-hidden">
              <div
                className="bg-green-600 h-full rounded-full transition-all"
                style={{ width: `${localB * scale}%` }}
              />
            </div>
            <span className="w-24 text-right text-sm font-medium">
              {formatValue(localB, datasetName)}
            </span>
          </div>
        </div>
        <p className="text-xs text-gray-500 mt-1">
          Disparity: {formatDisparity(localDisp, datasetName)}{' '}
          {localDisp > globalDisp ? (
            <span className="text-red-600">(Higher than global)</span>
          ) : (
            <span className="text-green-600">(Lower than global)</span>
          )}
        </p>
      </div>
    </div>
  );
}

// What-If Simulation Panel
function WhatIfPanel({
  conditions,
  sessionId,
  mutableFeatures,
  datasetName,
}: {
  conditions: SubpopulationCondition[];
  sessionId: string;
  mutableFeatures: string[];
  datasetName?: string;
}) {
  const [selectedTreatment, setSelectedTreatment] = useState('');
  const [interventionValue, setInterventionValue] = useState('');
  const [result, setResult] = useState<SimulationResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [treatmentOptions, setTreatmentOptions] = useState<Record<string, (string | number)[]>>({});

  // Fetch treatment options on mount
  useEffect(() => {
    api.getAttributeOptions('meps')
      .then((options) => setTreatmentOptions(options.treatments))
      .catch(console.error);
  }, []);

  // Reset intervention value when treatment changes
  const handleTreatmentChange = (treatment: string) => {
    setSelectedTreatment(treatment);
    const values = treatmentOptions[treatment] || [];
    setInterventionValue(values.length > 0 ? String(values[0]) : '');
  };

  const handleSimulate = useCallback(async () => {
    if (!selectedTreatment || !interventionValue) return;

    setLoading(true);
    setError(null);

    try {
      const simResult = await api.simulate(
        sessionId,
        conditions,
        selectedTreatment,
        interventionValue
      );
      setResult(simResult);
    } catch (err) {
      setError('Simulation failed. Please try again.');
      console.error('Simulation error:', err);
    } finally {
      setLoading(false);
    }
  }, [sessionId, conditions, selectedTreatment, interventionValue]);

  // Get available treatments - use API options if available, otherwise fall back to mutableFeatures
  const availableTreatments = Object.keys(treatmentOptions).length > 0
    ? Object.keys(treatmentOptions)
    : mutableFeatures;

  // Get values for selected treatment
  const treatmentValues = selectedTreatment ? (treatmentOptions[selectedTreatment] || []) : [];

  return (
    <div className="bg-purple-50 border border-purple-200 rounded-lg p-4">
      <h4 className="font-semibold text-purple-900 mb-3">
        What-If Simulation
      </h4>
      <p className="text-sm text-purple-700 mb-4">
        Explore what would happen if we changed a treatment variable for this
        subpopulation.
      </p>

      <div className="grid grid-cols-2 gap-3 mb-4">
        <div>
          <label className="label text-purple-800">Treatment Feature</label>
          <select
            value={selectedTreatment}
            onChange={(e) => handleTreatmentChange(e.target.value)}
            className="select text-sm"
          >
            <option value="">Select feature...</option>
            {availableTreatments.map((f) => (
              <option key={f} value={f}>
                {f}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="label text-purple-800">New Value</label>
          {treatmentValues.length > 0 ? (
            <select
              value={interventionValue}
              onChange={(e) => setInterventionValue(e.target.value)}
              className="select text-sm"
            >
              {treatmentValues.map((val) => (
                <option key={String(val)} value={String(val)}>
                  {String(val)}
                </option>
              ))}
            </select>
          ) : (
            <input
              type="text"
              value={interventionValue}
              onChange={(e) => setInterventionValue(e.target.value)}
              placeholder="Enter new value"
              className="input text-sm"
            />
          )}
        </div>
      </div>

      <button
        onClick={handleSimulate}
        disabled={!selectedTreatment || !interventionValue || loading}
        className="btn btn-primary w-full mb-4"
      >
        {loading ? 'Simulating...' : 'Run Simulation'}
      </button>

      {error && (
        <div className="text-red-600 text-sm mb-4">{error}</div>
      )}

      {result && (
        <div className="bg-white rounded-lg p-4 space-y-3">
          <div className="flex justify-between text-sm">
            <span className="text-gray-600">Before Disparity:</span>
            <span className="font-medium">{formatDisparity(result.before_disparity, datasetName)}</span>
          </div>
          <div className="flex justify-between text-sm">
            <span className="text-gray-600">After Disparity:</span>
            <span className="font-medium">{formatDisparity(result.after_disparity, datasetName)}</span>
          </div>
          <div className="flex justify-between text-sm">
            <span className="text-gray-600">Change:</span>
            <span
              className={`font-medium ${
                result.disparity_change < 0 ? 'text-green-600' : 'text-red-600'
              }`}
            >
              {result.disparity_change > 0 ? '+' : ''}
              {formatDisparity(result.disparity_change, datasetName)} (
              {result.disparity_change_percent.toFixed(1)}%)
            </span>
          </div>
          <div className="pt-3 border-t border-gray-200">
            <p className="text-sm text-gray-700">{result.explanation_text}</p>
          </div>
          <div className="text-xs text-gray-500">
            Affected individuals: {result.affected_subpopulation_size}
          </div>
        </div>
      )}
    </div>
  );
}

// Algorithm Transparency Panel with Jaccard Matrix
function AlgorithmTransparencyPanel({
  showTrace,
  setShowTrace,
}: {
  showTrace: boolean;
  setShowTrace: (show: boolean) => void;
}) {
  const [jaccardData, setJaccardData] = useState<{
    matrix: number[][];
    labels: string[];
  } | null>(null);

  // Fetch Jaccard matrix on mount
  useEffect(() => {
    api.getJaccardMatrix('meps')
      .then(setJaccardData)
      .catch(console.error);
  }, []);

  // Color function for Jaccard values (lower = more diverse = greener)
  const getJaccardColor = (value: number, isDiagonal: boolean) => {
    if (isDiagonal) return 'bg-gray-200';
    if (value === 0) return 'bg-green-200';
    if (value < 0.15) return 'bg-green-100';
    if (value < 0.3) return 'bg-yellow-100';
    if (value < 0.5) return 'bg-orange-100';
    return 'bg-red-100';
  };

  return (
    <div>
      <button
        onClick={() => setShowTrace(!showTrace)}
        className="text-sm text-gray-500 hover:text-gray-700"
      >
        {showTrace ? '▼' : '▶'} Algorithm Transparency
      </button>
      {showTrace && (
        <div className="mt-3 p-4 bg-gray-50 rounded-lg text-sm text-gray-600">
          {/* Jaccard Similarity Matrix */}
          {jaccardData && jaccardData.matrix.length > 0 && (
            <div>
              <h5 className="font-medium text-gray-700 mb-2">
                Jaccard Similarity Matrix
              </h5>
              <p className="text-xs text-gray-500 mb-2">
                Shows overlap between explanations. Lower values (green) = more diverse.
              </p>
              <div className="overflow-x-auto">
                <table className="text-xs border-collapse">
                  <thead>
                    <tr>
                      <th className="p-1"></th>
                      {jaccardData.labels.map((label, i) => (
                        <th key={i} className="p-1 text-center font-medium text-gray-600">
                          {label}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {jaccardData.matrix.map((row, i) => (
                      <tr key={i}>
                        <td className="p-1 font-medium text-gray-600">
                          {jaccardData.labels[i]}
                        </td>
                        {row.map((val, j) => (
                          <td
                            key={j}
                            className={`p-1 text-center border ${getJaccardColor(val, i === j)}`}
                          >
                            {val.toFixed(2)}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

// Explanation Card Component
function ExplanationCard({
  explanation,
  isSelected,
  onClick,
  datasetName,
  groupAName,
  groupBName,
}: {
  explanation: ExplanationSummary;
  isSelected: boolean;
  onClick: () => void;
  datasetName?: string;
  groupAName?: string;
  groupBName?: string;
}) {
  // Replace "Group A" and "Group B" in disparity_direction with friendly names
  const friendlyDirection = explanation.disparity_direction
    .replace(/Group A/gi, groupAName || 'Group A')
    .replace(/Group B/gi, groupBName || 'Group B');
  const hasExplanationText = !!explanation.explanation_text;

  return (
    <button
      onClick={onClick}
      className={`w-full text-left p-4 rounded-lg border transition-all ${
        isSelected
          ? 'border-primary-500 bg-primary-50 ring-2 ring-primary-200'
          : 'border-gray-200 hover:border-gray-300 hover:bg-gray-50'
      }`}
    >
      <div className="flex items-center justify-between mb-2">
        <span className="tag tag-blue">#{explanation.rank}</span>
      </div>

      {/* Show full explanation text with highlights if available */}
      {hasExplanationText ? (
        <div className="mb-3">
          <p className="text-sm text-gray-800 leading-relaxed">
            <HighlightedExplanation
              text={explanation.explanation_text!}
              subpopulationStr={explanation.subpopulation_str}
              treatmentStr={explanation.treatment_str}
            />
          </p>
        </div>
      ) : (
        <>
          <h4 className="font-medium text-gray-900 mb-2">
            {explanation.conditions_str || 'All data'}
          </h4>

          <div className="flex flex-wrap gap-2 mb-2">
            {explanation.conditions.map((c, idx) => (
              <span key={idx} className="tag tag-green text-xs">
                {c.attribute}={String(c.value)}
              </span>
            ))}
          </div>
        </>
      )}

      <div className="flex items-center justify-between text-sm">
        <span className="text-gray-600">
          Disparity: <strong>{formatDisparity(explanation.disparity, datasetName)}</strong>
        </span>
        <span className={`text-xs ${
          explanation.disparity_direction.includes('A')
            ? 'text-blue-600'
            : 'text-green-600'
        }`}>
          {friendlyDirection}
        </span>
      </div>

      <div className="mt-2 text-xs text-gray-500">
        Support: {(explanation.support * 100).toFixed(1)}%
      </div>
    </button>
  );
}

// Helper to create friendly group names from conditions
const getFriendlyGroupName = (group: { is_all?: boolean; conditions?: Array<{ attribute: string; operator: string; value: unknown }>; logic?: string } | null | undefined): string => {
  if (!group) return 'Not defined';
  if (group.is_all) return 'Everyone';
  if (!group.conditions || group.conditions.length === 0) return 'Not defined';

  const friendlyConditions = group.conditions.map(c => {
    const attr = String(c.attribute).toLowerCase();
    const val = String(c.value);
    const op = c.operator;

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

    if (op === '=' || op === '==') return `${c.attribute}: ${val}`;
    if (op === '!=' || op === '<>') return `${c.attribute} not ${val}`;
    return `${c.attribute} ${op} ${val}`;
  });

  const connector = group.logic === 'OR' ? ' or ' : ' and ';
  return friendlyConditions.join(connector);
};

// Main Explanations Page
export function ExplanationsPage() {
  const {
    session,
    datasetInfo,
    config,
    currentJob,
    setCurrentJob,
    explanations,
    setExplanations,
    selectedExplanation,
    setSelectedExplanation,
    featureConfigs,
    setCurrentStep,
  } = useStore();

  // Get friendly group names
  const groupAName = getFriendlyGroupName(config?.group_a);
  const groupBName = getFriendlyGroupName(config?.group_b);

  const resultsRef = useRef<HTMLDivElement>(null);

  // Scroll to results when explanations are loaded
  useEffect(() => {
    if (explanations.length > 0 && resultsRef.current) {
      resultsRef.current.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  }, [explanations]);

  // Poll job status
  useEffect(() => {
    if (!currentJob || currentJob.status === 'completed' || currentJob.status === 'failed') {
      return;
    }

    const pollInterval = setInterval(async () => {
      try {
        const status = await api.getJobStatus(currentJob.job_id);
        setCurrentJob(status);

        if (status.status === 'completed') {
          const results = await api.getExplanations(currentJob.job_id);
          setExplanations(results.explanations);
        }
      } catch (err) {
        console.error('Poll error:', err);
      }
    }, 1000);

    return () => clearInterval(pollInterval);
  }, [currentJob, setCurrentJob, setExplanations]);

  const handleSelectExplanation = useCallback(
    async (exp: ExplanationSummary) => {
      if (!currentJob) return;

      try {
        const detail = await api.getExplanationDetail(currentJob.job_id, exp.id);
        setSelectedExplanation(detail);
      } catch (err) {
        console.error('Failed to load explanation detail:', err);
      }
    },
    [currentJob, setSelectedExplanation]
  );

  const mutableFeatures = featureConfigs
    .filter((f) => f.mutability === 'mutable')
    .map((f) => f.name);

  return (
    <div className="space-y-6">
      {/* Help Panel */}
      <HelpPanel
        title="How to read explanations?"
        content="Each explanation shows a subpopulation (defined by conditions like 'Education=PhD AND Experience=10+') where the disparity between groups is particularly notable. The score indicates how significant this disparity is. You can explore each explanation in detail, see the causal path, and run what-if simulations to understand potential interventions."
      />

      {/* Progress/Status Section */}
      {currentJob && currentJob.status === 'running' && (
        <div className="card">
          <h2 className="text-xl font-semibold text-gray-900 mb-4">Analysis Running</h2>
          <div className="flex justify-between text-sm text-gray-600 mb-1">
            <span>Processing...</span>
            <span>{currentJob.progress.toFixed(0)}%</span>
          </div>
          <div className="w-full bg-gray-200 rounded-full h-2">
            <div
              className="bg-primary-600 h-2 rounded-full progress-bar"
              style={{ width: `${currentJob.progress}%` }}
            />
          </div>
        </div>
      )}

      {currentJob?.status === 'failed' && (
        <div className="card">
          <div className="p-4 bg-red-50 border border-red-200 rounded-lg text-red-700">
            Analysis failed: {currentJob.message || 'Unknown error'}
          </div>
        </div>
      )}

      {/* Results Section */}
      {explanations.length > 0 && (
        <div ref={resultsRef} className="grid grid-cols-1 lg:grid-cols-3 gap-6 items-stretch">
          {/* Explanation List */}
          <div className="lg:col-span-1 flex flex-col">
            <h3 className="font-semibold text-gray-900 mb-4">
              Top {explanations.length} Explanations
            </h3>
            <div className="flex-1 space-y-3 overflow-y-auto pr-1">
              {explanations.map((exp) => (
                <ExplanationCard
                  key={exp.id}
                  explanation={exp}
                  isSelected={selectedExplanation?.id === exp.id}
                  onClick={() => handleSelectExplanation(exp)}
                  datasetName={datasetInfo?.name}
                  groupAName={groupAName}
                  groupBName={groupBName}
                />
              ))}
            </div>
          </div>

          {/* Explanation Detail */}
          <div className="lg:col-span-2 flex flex-col">
            {selectedExplanation ? (
              <div className="card space-y-6 flex-1 overflow-y-auto">
                <div>
                  <h3 className="text-xl font-semibold text-gray-900 mb-2">
                    Explanation #{selectedExplanation.rank}
                  </h3>
                  <div className="flex flex-wrap gap-2">
                    {selectedExplanation.conditions.map((c, idx) => (
                      <span key={idx} className="tag tag-blue">
                        {c.attribute} {c.operator} {String(c.value)}
                      </span>
                    ))}
                  </div>
                  <p className="text-sm text-gray-600 mt-2">
                    Subpopulation size: {selectedExplanation.subpopulation_size.toLocaleString()}{' '}
                    ({(selectedExplanation.support * 100).toFixed(1)}% of data)
                  </p>
                </div>

                {/* Disparity Chart */}
                <div>
                  <h4 className="font-semibold text-gray-900 mb-3">
                    Disparity Comparison
                  </h4>
                  <DisparityChart data={selectedExplanation.disparity_data} datasetName={datasetInfo?.name} groupAName={groupAName} groupBName={groupBName} outcomeColumn={config?.outcome_column || undefined} />
                </div>

                {/* Treatments */}
                {selectedExplanation.treatments.length > 0 && (
                  <div>
                    <h4 className="font-semibold text-gray-900 mb-3">
                      Suggested Treatments
                    </h4>
                    <div className="space-y-2">
                      {selectedExplanation.treatments.map((t, idx) => (
                        <div
                          key={idx}
                          className="flex items-center justify-between p-3 bg-green-50 border border-green-200 rounded-lg"
                        >
                          <span className="font-medium text-green-800">
                            {t.attribute} → {String(t.value)}
                          </span>
                          {selectedExplanation.treatment_effects[t.attribute] && (
                            <span className="text-sm text-green-600">
                              ATE: {selectedExplanation.treatment_effects[t.attribute].ate1?.toFixed(3)}
                            </span>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Causal Path */}
                {selectedExplanation.causal_path.length > 0 && (
                  <div>
                    <h4 className="font-semibold text-gray-900 mb-3">
                      Causal Path
                    </h4>
                    <div className="flex items-center flex-wrap gap-2">
                      {selectedExplanation.causal_path.map((step, idx) => (
                        <div key={idx} className="flex items-center">
                          {idx === 0 && (
                            <span className="px-3 py-1 bg-blue-100 text-blue-800 rounded">
                              {step.from_node}
                            </span>
                          )}
                          <span className="mx-2 text-gray-400">→</span>
                          <span className="px-3 py-1 bg-blue-100 text-blue-800 rounded">
                            {step.to_node}
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Editable Conditions Panel - for demo video */}
                <EditableConditionsPanel
                  conditions={selectedExplanation.conditions}
                  treatments={selectedExplanation.treatments}
                  onConditionsChange={(newConditions) => {
                    // For demo: just log the changes
                    console.log('Conditions changed:', newConditions);
                  }}
                  onTreatmentChange={(newTreatment) => {
                    // For demo: just log the changes
                    console.log('Treatment changed:', newTreatment);
                  }}
                />

              </div>
            ) : (
              <div className="card flex items-center justify-center flex-1 min-h-[400px] text-gray-500">
                Select an explanation from the list to view details
              </div>
            )}
          </div>
        </div>
      )}

      {/* Navigation */}
      <div className="flex justify-between">
        <button
          onClick={() => setCurrentStep('graph')}
          className="btn btn-secondary"
        >
          ← Back: Graph
        </button>
        <div className="text-sm text-gray-500">
          {explanations.length > 0
            ? `Showing ${explanations.length} explanations`
            : 'Run analysis to see results'}
        </div>
      </div>
    </div>
  );
}
