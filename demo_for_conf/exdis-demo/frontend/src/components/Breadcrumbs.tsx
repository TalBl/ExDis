import { useStore } from '../store/useStore';
import type { WizardStep } from '../types';

const steps: { key: WizardStep; label: string; icon: string }[] = [
  { key: 'features', label: 'Features', icon: '1' },
  { key: 'graph', label: 'Graph', icon: '2' },
  { key: 'explanations', label: 'Explanations', icon: '3' },
];

export function Breadcrumbs() {
  const { currentStep, setCurrentStep, datasetId, config } = useStore();

  const canNavigateTo = (step: WizardStep): boolean => {
    const stepIndex = steps.findIndex((s) => s.key === step);
    const currentIndex = steps.findIndex((s) => s.key === currentStep);

    // Can always go back
    if (stepIndex < currentIndex) return true;

    // Check requirements for forward navigation
    switch (step) {
      case 'features':
        return !!datasetId;
      case 'graph':
        return !!datasetId && config?.is_complete === true;
      case 'explanations':
        return !!datasetId && config?.is_complete === true;
      default:
        return false;
    }
  };

  const getStepStatus = (step: WizardStep): 'complete' | 'current' | 'upcoming' => {
    const stepIndex = steps.findIndex((s) => s.key === step);
    const currentIndex = steps.findIndex((s) => s.key === currentStep);

    if (stepIndex < currentIndex) return 'complete';
    if (stepIndex === currentIndex) return 'current';
    return 'upcoming';
  };

  return (
    <nav className="bg-white border-b border-gray-200">
      <div className="max-w-[1920px] mx-auto px-4">
        <ol className="flex items-center justify-center py-4 space-x-4">
          {steps.map((step, idx) => {
            const status = getStepStatus(step.key);
            const canNavigate = canNavigateTo(step.key);

            return (
              <li key={step.key} className="flex items-center">
                {idx > 0 && (
                  <div
                    className={`w-12 h-0.5 mx-2 ${
                      status === 'upcoming' ? 'bg-gray-200' : 'bg-primary-600'
                    }`}
                  />
                )}
                <button
                  onClick={() => canNavigate && setCurrentStep(step.key)}
                  disabled={!canNavigate}
                  className={`flex items-center space-x-2 px-4 py-2 rounded-lg transition-colors ${
                    status === 'current'
                      ? 'bg-primary-100 text-primary-700 font-medium'
                      : status === 'complete'
                      ? 'text-primary-600 hover:bg-primary-50'
                      : 'text-gray-400 cursor-not-allowed'
                  }`}
                >
                  <span
                    className={`w-6 h-6 flex items-center justify-center rounded-full text-sm ${
                      status === 'current'
                        ? 'bg-primary-600 text-white'
                        : status === 'complete'
                        ? 'bg-primary-600 text-white'
                        : 'bg-gray-200 text-gray-500'
                    }`}
                  >
                    {status === 'complete' ? '✓' : step.icon}
                  </span>
                  <span>{step.label}</span>
                </button>
              </li>
            );
          })}
        </ol>
      </div>
    </nav>
  );
}
