import { TriangleAlert } from 'lucide-react';

export function DemoBanner() {
  return (
    <p className="bg-amber-100 px-4 py-2 text-center text-sm font-medium text-balance text-amber-900 print:border-2 print:border-amber-900 print:py-1">
      <TriangleAlert className="mr-2 inline h-4 w-4 align-text-bottom" aria-hidden />
      Demo. Not reviewed by a clinician. Not medical advice.
    </p>
  );
}
