import { useState, useEffect } from 'react';
import { api } from '../api/client';
import type { GroupDefinition, GroupCondition, DatasetInfo } from '../types';

interface GroupConditionBuilderProps {
  label: string;
  group: GroupDefinition;
  onChange: (group: GroupDefinition) => void;
  datasetId: string | null;
  datasetInfo: DatasetInfo | null;
  excludeColumns?: string[];  // Columns to exclude from attribute selection
}

// Operators for text/boolean columns
const TEXT_OPERATORS = [
  { value: '=', label: '=' },
  { value: '!=', label: '!=' },
  { value: 'contains', label: 'contains' },
  { value: 'not contains', label: 'not contains' },
];

// Operators for numeric columns
const NUMERIC_OPERATORS = [
  { value: '=', label: '=' },
  { value: '!=', label: '!=' },
  { value: '>', label: '>' },
  { value: '<', label: '<' },
  { value: '>=', label: '>=' },
  { value: '<=', label: '<=' },
];

export function GroupConditionBuilder({
  label,
  group,
  onChange,
  datasetId,
  datasetInfo,
  excludeColumns = [],
}: GroupConditionBuilderProps) {
  const [columnValues, setColumnValues] = useState<Record<string, unknown[]>>({});

  // Fetch values for columns used in conditions
  useEffect(() => {
    if (!datasetId) return;

    const fetchValuesForConditions = async () => {
      const newValues: Record<string, unknown[]> = { ...columnValues };

      for (const condition of group.conditions) {
        if (condition.attribute && !newValues[condition.attribute]) {
          try {
            const result = await api.getColumnValues(datasetId, condition.attribute);
            newValues[condition.attribute] = result.values;
          } catch (err) {
            console.error('Failed to fetch values for', condition.attribute);
          }
        }
      }

      setColumnValues(newValues);
    };

    fetchValuesForConditions();
  }, [datasetId, group.conditions]);

  const fetchColumnValues = async (column: string) => {
    if (!datasetId || columnValues[column]) return;

    try {
      const result = await api.getColumnValues(datasetId, column);
      setColumnValues((prev) => ({ ...prev, [column]: result.values }));
    } catch (err) {
      console.error('Failed to fetch values for', column);
    }
  };

  const handleToggleAll = () => {
    onChange({
      ...group,
      is_all: !group.is_all,
      conditions: group.is_all ? [] : group.conditions,
    });
  };

  const handleAddCondition = () => {
    onChange({
      ...group,
      conditions: [
        ...group.conditions,
        { attribute: '', operator: '=' as const, value: '' },
      ],
    });
  };

  const handleRemoveCondition = (index: number) => {
    onChange({
      ...group,
      conditions: group.conditions.filter((_, i) => i !== index),
    });
  };

  // Helper to check if a column is numeric
  const isNumericColumn = (columnName: string): boolean => {
    return datasetInfo?.numeric_columns?.includes(columnName) || false;
  };

  // Get appropriate operators for a column
  const getOperatorsForColumn = (columnName: string) => {
    return isNumericColumn(columnName) ? NUMERIC_OPERATORS : TEXT_OPERATORS;
  };

  const handleConditionChange = (
    index: number,
    field: keyof GroupCondition,
    value: unknown
  ) => {
    const newConditions = [...group.conditions];
    newConditions[index] = { ...newConditions[index], [field]: value };

    // If attribute changed, reset value and operator
    if (field === 'attribute' && typeof value === 'string') {
      newConditions[index].value = '';
      // Reset operator to '=' when changing attribute
      newConditions[index].operator = '=';
      fetchColumnValues(value);
    }

    onChange({ ...group, conditions: newConditions });
  };

  const handleLogicChange = (logic: 'AND' | 'OR') => {
    onChange({ ...group, logic });
  };

  const availableColumns = datasetInfo?.column_names.filter(
    (col) => !excludeColumns.includes(col)
  ) || [];

  return (
    <div className="border border-gray-200 rounded-lg p-4 bg-gray-50 overflow-hidden">
      <div className="flex items-center justify-between mb-3">
        <h4 className="font-medium text-gray-800">{label}</h4>
        <label className="flex items-center space-x-2 cursor-pointer">
          <input
            type="checkbox"
            checked={group.is_all}
            onChange={handleToggleAll}
            className="rounded border-gray-300 text-primary-600 focus:ring-primary-500"
          />
          <span className="text-sm text-gray-600">ALL (entire dataset)</span>
        </label>
      </div>

      {!group.is_all && (
        <>
          {/* Logic toggle */}
          {group.conditions.length > 1 && (
            <div className="flex items-center space-x-2 mb-3">
              <span className="text-sm text-gray-600">Combine conditions with:</span>
              <div className="flex rounded-lg overflow-hidden border border-gray-300">
                <button
                  type="button"
                  onClick={() => handleLogicChange('AND')}
                  className={`px-3 py-1 text-sm font-medium transition-colors ${
                    group.logic === 'AND'
                      ? 'bg-primary-600 text-white'
                      : 'bg-white text-gray-700 hover:bg-gray-100'
                  }`}
                >
                  AND
                </button>
                <button
                  type="button"
                  onClick={() => handleLogicChange('OR')}
                  className={`px-3 py-1 text-sm font-medium transition-colors ${
                    group.logic === 'OR'
                      ? 'bg-primary-600 text-white'
                      : 'bg-white text-gray-700 hover:bg-gray-100'
                  }`}
                >
                  OR
                </button>
              </div>
            </div>
          )}

          {/* Conditions */}
          <div className="space-y-2">
            {group.conditions.map((condition, index) => (
              <div key={index} className="flex items-center gap-2">
                {/* Attribute */}
                <select
                  value={condition.attribute}
                  onChange={(e) =>
                    handleConditionChange(index, 'attribute', e.target.value)
                  }
                  className="flex-1 min-w-0 px-2 py-1.5 border border-gray-300 rounded text-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
                >
                  <option value="">Attribute...</option>
                  {availableColumns.map((col) => (
                    <option key={col} value={col}>
                      {col}
                    </option>
                  ))}
                </select>

                {/* Operator */}
                <select
                  value={condition.operator}
                  onChange={(e) =>
                    handleConditionChange(index, 'operator', e.target.value)
                  }
                  className="w-24 flex-shrink-0 px-1 py-1.5 border border-gray-300 rounded text-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
                >
                  {getOperatorsForColumn(condition.attribute).map((op) => (
                    <option key={op.value} value={op.value}>
                      {op.label}
                    </option>
                  ))}
                </select>

                {/* Value - use text input for contains/not contains, dropdown for others */}
                {(condition.operator === 'contains' || condition.operator === 'not contains') ? (
                  <input
                    type="text"
                    value={String(condition.value)}
                    onChange={(e) =>
                      handleConditionChange(index, 'value', e.target.value)
                    }
                    placeholder="Enter value..."
                    className="flex-1 min-w-0 px-2 py-1.5 border border-gray-300 rounded text-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
                  />
                ) : columnValues[condition.attribute]?.length ? (
                  <select
                    value={String(condition.value)}
                    onChange={(e) =>
                      handleConditionChange(index, 'value', e.target.value)
                    }
                    className="flex-1 min-w-0 px-2 py-1.5 border border-gray-300 rounded text-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
                  >
                    <option value="">Value...</option>
                    {columnValues[condition.attribute].map((val) => (
                      <option key={String(val)} value={String(val)}>
                        {String(val)}
                      </option>
                    ))}
                  </select>
                ) : (
                  <input
                    type="text"
                    value={String(condition.value)}
                    onChange={(e) =>
                      handleConditionChange(index, 'value', e.target.value)
                    }
                    placeholder="Value..."
                    className="flex-1 min-w-0 px-2 py-1.5 border border-gray-300 rounded text-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
                  />
                )}

                {/* Remove button */}
                <button
                  type="button"
                  onClick={() => handleRemoveCondition(index)}
                  className="flex-shrink-0 p-1.5 text-red-500 hover:text-red-700 hover:bg-red-50 rounded"
                  title="Remove condition"
                >
                  <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                  </svg>
                </button>
              </div>
            ))}
          </div>

          {/* Add condition button */}
          <button
            type="button"
            onClick={handleAddCondition}
            className="mt-3 flex items-center space-x-1 text-sm text-primary-600 hover:text-primary-700"
          >
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
            </svg>
            <span>Add condition</span>
          </button>

          {group.conditions.length === 0 && (
            <p className="text-sm text-gray-500 mt-2 italic">
              No conditions defined. Click "Add condition" or check "ALL" to include entire dataset.
            </p>
          )}
        </>
      )}

      {group.is_all && (
        <p className="text-sm text-green-600 italic">
          This group includes all records in the dataset.
        </p>
      )}
    </div>
  );
}
