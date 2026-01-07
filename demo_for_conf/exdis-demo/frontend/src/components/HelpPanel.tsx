import { useState } from 'react';

interface HelpPanelProps {
  title: string;
  content: string;
  defaultOpen?: boolean;
}

export function HelpPanel({ title, content, defaultOpen = false }: HelpPanelProps) {
  const [isOpen, setIsOpen] = useState(defaultOpen);

  return (
    <div className="bg-blue-50 border border-blue-200 rounded-lg overflow-hidden">
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="w-full px-4 py-3 flex items-center justify-between text-left hover:bg-blue-100 transition-colors"
      >
        <div className="flex items-center space-x-2">
          <span className="text-blue-600 text-lg">?</span>
          <span className="font-medium text-blue-900">{title}</span>
        </div>
        <span className="text-blue-600">{isOpen ? '−' : '+'}</span>
      </button>
      {isOpen && (
        <div className="px-4 py-3 border-t border-blue-200 text-sm text-blue-800">
          {content}
        </div>
      )}
    </div>
  );
}
