import { AlertCircle, RotateCw } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';

interface GenerationErrorProps {
  procedureName: string;
  reason: string;
  onRetry: () => void;
}

export function GenerationError({
  procedureName,
  reason,
  onRetry,
}: GenerationErrorProps) {
  return (
    <Card role="alert" className="border-red-200 bg-red-50">
      <CardContent className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-start gap-3">
          <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-red-600" />
          <div className="min-w-0">
            <p className="font-medium text-red-800">
              Could not generate the {procedureName} handout
            </p>
            <p className="mt-1 break-words text-sm text-red-700">{reason}</p>
          </div>
        </div>
        <Button variant="outline" onClick={onRetry}>
          <RotateCw className="h-4 w-4" />
          Retry
        </Button>
      </CardContent>
    </Card>
  );
}
