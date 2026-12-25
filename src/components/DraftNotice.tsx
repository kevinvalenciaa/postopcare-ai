import { TriangleAlert } from 'lucide-react';

export const DRAFT_LABEL = 'Draft. Written without sources. Not reviewed.';

export function DraftNotice() {
  return (
    <p className="flex items-center gap-3 rounded-lg border border-amber-300 bg-amber-50 px-4 py-3 font-medium text-amber-900">
      <TriangleAlert className="h-5 w-5 shrink-0" />
      {DRAFT_LABEL}
    </p>
  );
}
