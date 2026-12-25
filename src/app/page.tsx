'use client';

import { useState, useCallback } from 'react';
import { Header } from '@/components/Header';
import { ProcedureSelect } from '@/components/ProcedureSelect';
import { GenerateButton } from '@/components/GenerateButton';
import { ProgressIndicator } from '@/components/ProgressIndicator';
import { GenerationError } from '@/components/GenerationError';
import { HandoutDisplay } from '@/components/HandoutDisplay';
import { getProcedureById } from '@/data/procedures';
import { generateHandout } from '@/lib/generateHandout';
import { Handout } from '@/types';
import { FileText, Info } from 'lucide-react';
import { Card, CardContent } from '@/components/ui/card';

export default function Home() {
  const [selectedProcedure, setSelectedProcedure] = useState<string | null>(null);
  const [isGenerating, setIsGenerating] = useState(false);
  const [handout, setHandout] = useState<Handout | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleProcedureChange = (procedureId: string) => {
    setSelectedProcedure(procedureId);
    setError(null);
  };

  const handleGenerate = useCallback(async () => {
    if (!selectedProcedure) return;

    setIsGenerating(true);
    setHandout(null);
    setError(null);

    try {
      setHandout(await generateHandout(selectedProcedure));
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setIsGenerating(false);
    }
  }, [selectedProcedure]);

  const procedure = selectedProcedure
    ? getProcedureById(selectedProcedure)
    : undefined;
  const canGenerate = selectedProcedure !== null && !isGenerating;

  return (
    <div className="min-h-screen bg-gray-50">
      <Header />

      <main className="container mx-auto px-4 py-8">
        {/* Selection Area */}
        <div className="mb-8">
          <Card>
            <CardContent className="pt-6">
              <div className="flex flex-col gap-4 sm:flex-row sm:items-end">
                <div className="flex-1">
                  <label className="mb-2 block text-sm font-medium text-gray-700">
                    Select Procedure
                  </label>
                  <ProcedureSelect
                    value={selectedProcedure}
                    onValueChange={handleProcedureChange}
                    disabled={isGenerating}
                  />
                </div>
                <GenerateButton
                  onClick={handleGenerate}
                  disabled={!canGenerate}
                  isLoading={isGenerating}
                />
              </div>

              {/* Info message */}
              {!selectedProcedure && !handout && (
                <div className="mt-4 flex items-start gap-2 rounded-lg bg-blue-50 p-3 text-sm text-blue-700">
                  <Info className="mt-0.5 h-4 w-4 shrink-0" />
                  <p>
                    Select a procedure and click &quot;Generate Handout&quot; to
                    draft patient instructions. An AI model writes the draft
                    without medical sources, and nobody has reviewed it.
                  </p>
                </div>
              )}
            </CardContent>
          </Card>
        </div>

        {/* Error Message */}
        {error && procedure && (
          <div className="mb-8">
            <GenerationError
              procedureName={procedure.name}
              reason={error}
              onRetry={handleGenerate}
            />
          </div>
        )}

        {/* Progress Indicator */}
        {isGenerating && (
          <div className="mb-8">
            <ProgressIndicator />
          </div>
        )}

        {/* Generated Handout */}
        {handout && !isGenerating && <HandoutDisplay handout={handout} />}

        {/* Empty State */}
        {!handout && !isGenerating && !error && (
          <div className="flex flex-col items-center justify-center rounded-lg border-2 border-dashed border-gray-200 bg-white py-16">
            <FileText className="h-16 w-16 text-gray-300" />
            <h3 className="mt-4 text-lg font-medium text-gray-900">
              No Handout Generated
            </h3>
            <p className="mt-2 text-sm text-gray-500">
              Select a procedure above to generate patient instructions
            </p>
          </div>
        )}
      </main>

      {/* Footer */}
      <footer className="border-t bg-white py-6">
        <div className="container mx-auto px-4">
          <p className="text-center text-sm text-gray-500">
            PostopCare Demo v0.1 — AI-powered post-operative patient education
          </p>
        </div>
      </footer>
    </div>
  );
}
