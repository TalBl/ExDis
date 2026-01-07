import { useState, useCallback } from 'react';
import { useStore } from '../store/useStore';
import { api } from '../api/client';

export function WelcomePage() {
  const {
    session,
    setDataset,
    setCurrentStep,
    setIsLoading,
    setError,
    isLoading,
  } = useStore();

  const [isDragging, setIsDragging] = useState(false);
  const [uploadedFileName, setUploadedFileName] = useState<string | null>(null);

  // Load MEPS dataset as default
  const handleUseDefault = useCallback(async () => {
    if (!session) return;

    setIsLoading(true);
    setError(null);

    try {
      const result = await api.loadSampleDataset(session.session_id, 'meps');
      setDataset(result.dataset_id, result.info, result.preview, result.defaults);
      setCurrentStep('features');
    } catch (err) {
      setError('Failed to load default dataset.');
      console.error('Dataset load error:', err);
    } finally {
      setIsLoading(false);
    }
  }, [session, setDataset, setCurrentStep, setIsLoading, setError]);

  // Handle file upload
  const handleFileUpload = useCallback(async (file: File) => {
    if (!session || !file) return;

    setIsLoading(true);
    setError(null);
    setUploadedFileName(file.name);

    try {
      const result = await api.uploadDataset(session.session_id, file);
      setDataset(result.dataset_id, result.info, result.preview, null);
      setCurrentStep('features');
    } catch (err) {
      setError('Failed to upload file. Please ensure it is a valid CSV.');
      setUploadedFileName(null);
      console.error('Upload error:', err);
    } finally {
      setIsLoading(false);
    }
  }, [session, setDataset, setCurrentStep, setIsLoading, setError]);

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) handleFileUpload(file);
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    const file = e.dataTransfer.files?.[0];
    if (file && file.name.endsWith('.csv')) {
      handleFileUpload(file);
    } else {
      setError('Please upload a CSV file.');
    }
  };

  return (
    <div className="min-h-[70vh] flex items-center justify-center">
      <div className="max-w-4xl mx-auto text-center">
        {/* Logo/Icon */}
        <div className="mb-6">
          <div className="inline-flex items-center justify-center w-20 h-20 rounded-full bg-gradient-to-br from-primary-500 to-primary-700 shadow-lg shadow-primary-500/30">
            <svg className="w-10 h-10 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
            </svg>
          </div>
        </div>

        {/* Title */}
        <h1 className="text-4xl font-bold text-gray-900 mb-3">
          Welcome to <span className="text-primary-600">ExDis</span>
        </h1>

        {/* Subtitle */}
        <p className="text-lg text-gray-600 mb-8">
          Discover and explain disparities in your data
        </p>

        {/* Main Content Card */}
        <div className="bg-white rounded-2xl shadow-xl p-8 mb-6">
          {/* Features Row */}
          <div className="grid grid-cols-3 gap-4 mb-8">
            <div className="flex flex-col items-center text-center p-3 rounded-xl bg-blue-50">
              <div className="w-10 h-10 rounded-full bg-blue-100 flex items-center justify-center mb-2">
                <svg className="w-5 h-5 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
                </svg>
              </div>
              <h3 className="font-semibold text-gray-900 text-sm">Discover</h3>
              <p className="text-xs text-gray-600">Find hidden disparities</p>
            </div>

            <div className="flex flex-col items-center text-center p-3 rounded-xl bg-green-50">
              <div className="w-10 h-10 rounded-full bg-green-100 flex items-center justify-center mb-2">
                <svg className="w-5 h-5 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
              </div>
              <h3 className="font-semibold text-gray-900 text-sm">Explain</h3>
              <p className="text-xs text-gray-600">Understand the causes</p>
            </div>

            <div className="flex flex-col items-center text-center p-3 rounded-xl bg-purple-50">
              <div className="w-10 h-10 rounded-full bg-purple-100 flex items-center justify-center mb-2">
                <svg className="w-5 h-5 text-purple-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
                </svg>
              </div>
              <h3 className="font-semibold text-gray-900 text-sm">Intervene</h3>
              <p className="text-xs text-gray-600">Simulate solutions</p>
            </div>
          </div>

          {/* Divider */}
          <div className="border-t border-gray-200 my-6"></div>

          {/* Upload Section */}
          <h2 className="text-lg font-semibold text-gray-900 mb-4">Get Started</h2>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* Upload CSV Option */}
            <div
              className={`border-2 border-dashed rounded-xl p-6 transition-all cursor-pointer ${
                isDragging
                  ? 'border-primary-500 bg-primary-50'
                  : 'border-gray-300 hover:border-primary-400 hover:bg-gray-50'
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
                id="csv-upload"
                disabled={isLoading}
              />
              <label htmlFor="csv-upload" className="cursor-pointer flex flex-col items-center">
                <div className="w-14 h-14 rounded-full bg-gray-100 flex items-center justify-center mb-3">
                  <svg className="w-7 h-7 text-gray-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
                  </svg>
                </div>
                <h3 className="font-semibold text-gray-900 mb-1">Upload Your Data</h3>
                <p className="text-sm text-gray-500 text-center">
                  Drag & drop a CSV file or click to browse
                </p>
                {uploadedFileName && (
                  <p className="mt-2 text-sm text-primary-600">{uploadedFileName}</p>
                )}
              </label>
            </div>

            {/* Use Default Option */}
            <button
              onClick={handleUseDefault}
              disabled={isLoading}
              className="border-2 border-gray-200 rounded-xl p-6 transition-all hover:border-primary-400 hover:bg-gray-50 text-left"
            >
              <div className="flex flex-col items-center">
                <div className="w-14 h-14 rounded-full bg-primary-100 flex items-center justify-center mb-3">
                  <span className="text-2xl">🏥</span>
                </div>
                <h3 className="font-semibold text-gray-900 mb-1">Use Demo Dataset</h3>
                <p className="text-sm text-gray-500 text-center">
                  Medical Expenditure Panel Survey
                </p>
                <p className="mt-2 text-xs text-gray-400">
                  11,210 individuals • Mental health comparison
                </p>
              </div>
            </button>
          </div>

          {isLoading && (
            <div className="mt-6 flex items-center justify-center text-primary-600">
              <svg className="animate-spin h-5 w-5 mr-2" fill="none" viewBox="0 0 24 24">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
              </svg>
              Loading...
            </div>
          )}
        </div>

        {/* Footer note */}
        <p className="text-sm text-gray-500">
          Based on the research paper: "ExDis: Explaining Disparate Trends in Data"
        </p>
      </div>
    </div>
  );
}
