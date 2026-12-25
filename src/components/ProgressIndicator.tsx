import { Loader2 } from 'lucide-react';
import { Card, CardContent } from '@/components/ui/card';

export function ProgressIndicator() {
  return (
    <Card role="status" className="border-blue-200 bg-blue-50/50">
      <CardContent className="flex items-start gap-3">
        <Loader2 className="mt-0.5 h-5 w-5 shrink-0 animate-spin text-blue-600" />
        <div>
          <p className="font-medium text-blue-800">Writing a draft handout...</p>
          <p className="mt-1 text-sm text-blue-700">
            The AI model writes one section at a time, so this can take a while.
            Keep this page open.
          </p>
        </div>
      </CardContent>
    </Card>
  );
}
