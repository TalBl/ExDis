import { useState, useCallback, useEffect } from 'react';
import { useStore } from '../store/useStore';
import { api } from '../api/client';
import { HelpPanel } from '../components/HelpPanel';

// Paper datasets configuration
const PAPER_DATASETS = [
  {
    key: 'meps',
    name: 'MEPS',
    fullName: 'Medical Expenditure Panel Survey',
    description: 'Health survey data comparing nervous feelings across demographics',
    outcome: 'FeltNervous',
    icon: '🏥',
  },
  {
    key: 'so',
    name: 'SO',
    fullName: 'Stack Overflow Developer Survey',
    description: 'Developer salary data across gender groups',
    outcome: 'ConvertedSalary',
    icon: '💻',
  },
  {
    key: 'acs',
    name: 'ACS',
    fullName: 'American Community Survey',
    description: 'Census data on health insurance coverage',
    outcome: 'HealthInsuranceCoverageRecode',
    icon: '📋',
  },
];

export function DataPage() {
  const {
    session,
    datasetInfo,
    datasetPreview,
    setDataset,
    setCurrentStep,
    setIsLoading,
    setError,
    isLoading,
  } = useStore();

  const [selectedDataset, setSelectedDataset] = useState<string | null>(null);
  const [isDragging, setIsDragging] = useState(false);
  const [selectedColumns, setSelectedColumns] = useState<string[]>([]);
  const [showColumnSelector, setShowColumnSelector] = useState(false);

  // Initialize selected columns when dataset changes
  useEffect(() => {
    if (datasetInfo) {
      // Default to first 8 columns
      setSelectedColumns(datasetInfo.column_names.slice(0, 8));
    }
  }, [datasetInfo]);

  const handleLoadDataset = useCallback(
    async (datasetKey: string) => {
      if (!session) return;

      setIsLoading(true);
      setError(null);
      setSelectedDataset(datasetKey);

      try {
        const result = await api.loadSampleDataset(session.session_id, datasetKey);
        setDataset(result.dataset_id, result.info, result.preview, result.defaults);
      } catch (err) {
        setError(`Failed to load ${datasetKey.toUpperCase()} dataset.`);
        console.error('Dataset load error:', err);
        setSelectedDataset(null);
      } finally {
        setIsLoading(false);
      }
    },
    [session, setDataset, setIsLoading, setError]
  );

  const handleFileUpload = useCallback(
    async (file: File) => {
      if (!session) return;

      if (!file.name.endsWith('.csv')) {
        setError('Please upload a CSV file');
        return;
      }

      setIsLoading(true);
      setError(null);
      setSelectedDataset(null);

      try {
        const result = await api.uploadDataset(session.session_id, file);
        setDataset(result.dataset_id, result.info, result.preview);
      } catch (err) {
        setError('Failed to upload dataset. Please check the file format.');
        console.error('Upload error:', err);
      } finally {
        setIsLoading(false);
      }
    },
    [session, setDataset, setIsLoading, setError]
  );

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setIsDragging(false);

      const file = e.dataTransfer.files[0];
      if (file) {
        handleFileUpload(file);
      }
    },
    [handleFileUpload]
  );

  const handleFileSelect = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const file = e.target.files?.[0];
      if (file) {
        handleFileUpload(file);
      }
    },
    [handleFileUpload]
  );

  const toggleColumn = (column: string) => {
    setSelectedColumns((prev) =>
      prev.includes(column)
        ? prev.filter((c) => c !== column)
        : [...prev, column]
    );
  };

  const selectAllColumns = () => {
    if (datasetInfo) {
      setSelectedColumns(datasetInfo.column_names);
    }
  };

  const clearAllColumns = () => {
    setSelectedColumns([]);
  };

  return (
    <div className="space-y-6">
      {/* Help Panel */}
      <HelpPanel
        title="What is this step about?"
        content="In this step, you'll select a dataset to analyze. Choose one of the three datasets from the ExDis paper, or upload your own CSV file. Each dataset contains different types of disparity patterns."
        defaultOpen={false}
      />

      {/* Dataset Selection */}
      <div className="card">
        <h2 className="text-xl font-semibold text-gray-900 mb-4">
          Select a Dataset from the Paper
        </h2>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {PAPER_DATASETS.map((dataset) => (
            <button
              key={dataset.key}
              onClick={() => handleLoadDataset(dataset.key)}
              disabled={isLoading}
              className={`p-6 rounded-xl border-2 text-center transition-all ${
                selectedDataset === dataset.key
                  ? 'border-primary-500 bg-primary-50 ring-2 ring-primary-200'
                  : 'border-gray-200 hover:border-primary-300 hover:bg-gray-50'
              } ${isLoading ? 'opacity-50 cursor-not-allowed' : ''}`}
            >
              <div className="text-4xl mb-3 flex justify-center">{dataset.icon}</div>
              <h3 className="font-bold text-lg text-gray-900 mb-1">
                {dataset.name}
              </h3>
              <p className="text-sm text-gray-600 mb-2">{dataset.fullName}</p>
              <p className="text-xs text-gray-500 mb-3">{dataset.description}</p>
              <div className="text-xs">
                <span className="tag tag-blue">Outcome: {dataset.outcome}</span>
              </div>
              {selectedDataset === dataset.key && isLoading && (
                <div className="mt-3 text-sm text-primary-600">Loading...</div>
              )}
            </button>
          ))}
        </div>
      </div>

      {/* Custom Upload Section - Collapsible when dataset is selected */}
      {!datasetInfo ? (
        <div className="card">
          <h3 className="font-medium text-gray-700 mb-3">Or Upload Your Own CSV</h3>
          <div
            className={`border-2 border-dashed rounded-lg p-6 text-center transition-colors ${
              isDragging
                ? 'border-primary-500 bg-primary-50'
                : 'border-gray-300 hover:border-gray-400'
            }`}
            onDragOver={(e) => {
              e.preventDefault();
              setIsDragging(true);
            }}
            onDragLeave={() => setIsDragging(false)}
            onDrop={handleDrop}
          >
            <input
              type="file"
              accept=".csv"
              onChange={handleFileSelect}
              className="hidden"
              id="file-upload"
              disabled={isLoading}
            />
            <label
              htmlFor="file-upload"
              className="cursor-pointer flex flex-col items-center"
            >
              <div className="text-3xl mb-2">📁</div>
              <p className="text-gray-600 text-sm">
                Drag and drop a CSV file here, or click to browse
              </p>
            </label>
          </div>
        </div>
      ) : null}

      {/* Dataset Preview */}
      {datasetInfo && (
        <div className="card">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-xl font-semibold text-gray-900">
              {datasetInfo.name}
            </h2>
            <div className="flex items-center space-x-4 text-sm text-gray-600">
              <span className="tag tag-blue">
                {datasetInfo.rows.toLocaleString()} rows
              </span>
              <span className="tag tag-green">
                {datasetInfo.columns} columns
              </span>
            </div>
          </div>

          {/* Column Selector */}
          <div className="mb-4">
            <div className="flex items-center justify-between mb-2">
              <button
                onClick={() => setShowColumnSelector(!showColumnSelector)}
                className="flex items-center space-x-2 text-sm text-primary-600 hover:text-primary-700"
              >
                <span>{showColumnSelector ? '▼' : '▶'}</span>
                <span>
                  Select Columns to Display ({selectedColumns.length} of{' '}
                  {datasetInfo.column_names.length} selected)
                </span>
              </button>
              {showColumnSelector && (
                <div className="flex space-x-2">
                  <button
                    onClick={selectAllColumns}
                    className="text-xs text-primary-600 hover:text-primary-700"
                  >
                    Select All
                  </button>
                  <span className="text-gray-300">|</span>
                  <button
                    onClick={clearAllColumns}
                    className="text-xs text-gray-500 hover:text-gray-700"
                  >
                    Clear All
                  </button>
                </div>
              )}
            </div>

            {showColumnSelector && (
              <div className="p-4 bg-gray-50 rounded-lg border border-gray-200 max-h-48 overflow-y-auto">
                <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-2">
                  {datasetInfo.column_names.map((col) => (
                    <label
                      key={col}
                      className="flex items-center space-x-2 text-sm cursor-pointer hover:bg-gray-100 p-1 rounded"
                    >
                      <input
                        type="checkbox"
                        checked={selectedColumns.includes(col)}
                        onChange={() => toggleColumn(col)}
                        className="rounded border-gray-300 text-primary-600 focus:ring-primary-500"
                      />
                      <span className="truncate" title={col}>
                        {col}
                      </span>
                    </label>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* Preview Table */}
          {selectedColumns.length > 0 ? (
            <div className="overflow-x-auto">
              <table className="data-table">
                <thead>
                  <tr>
                    {selectedColumns.map((col) => (
                      <th key={col} className="whitespace-nowrap">
                        {col}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {datasetPreview.slice(0, 10).map((row, idx) => (
                    <tr key={idx}>
                      {selectedColumns.map((col) => (
                        <td key={col} className="max-w-[200px] truncate">
                          {String(row[col] ?? '')}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="text-center text-gray-500 py-8">
              Select at least one column to display the preview
            </div>
          )}

          <p className="text-sm text-gray-500 mt-4">
            Showing first {Math.min(10, datasetPreview.length)} rows of{' '}
            {datasetInfo.rows.toLocaleString()} total
          </p>
        </div>
      )}

      {/* Navigation */}
      <div className="flex justify-end">
        <button
          onClick={() => setCurrentStep('features')}
          disabled={!datasetInfo}
          className="btn btn-primary"
        >
          Next: Configure Features →
        </button>
      </div>
    </div>
  );
}
