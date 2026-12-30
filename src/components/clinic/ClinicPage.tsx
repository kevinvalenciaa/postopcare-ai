import { TriangleAlert } from 'lucide-react';
import { ClinicHeader } from './ClinicHeader';

/** The frame of every screen a clinician sees. */
export function ClinicPage({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-screen bg-gray-50 text-gray-900">
      <p className="bg-amber-100 px-4 py-2 text-center text-sm font-medium text-balance text-amber-900">
        <TriangleAlert className="mr-2 inline h-4 w-4 align-text-bottom" aria-hidden />
        Demo clinic. Not for real patients.
      </p>
      <ClinicHeader />
      <main className="mx-auto max-w-6xl px-4 py-8">{children}</main>
    </div>
  );
}
