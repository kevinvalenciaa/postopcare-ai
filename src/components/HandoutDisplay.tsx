'use client';

import { useRef } from 'react';
import { FileText, Calendar } from 'lucide-react';
import { Card, CardHeader, CardTitle } from '@/components/ui/card';
import { SectionCard } from './SectionCard';
import { CitationsList } from './CitationsList';
import { DraftNotice } from './DraftNotice';
import { Handout } from '@/types';

interface HandoutDisplayProps {
  handout: Handout;
}

export function HandoutDisplay({ handout }: HandoutDisplayProps) {
  const citationsRef = useRef<HTMLDivElement>(null);

  const handleCitationClick = () => {
    citationsRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const formattedDate = new Date(handout.generatedAt).toLocaleDateString(
    'en-US',
    {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    }
  );

  return (
    <div className="space-y-6">
      {/* Header */}
      <Card className="bg-gradient-to-r from-blue-600 to-blue-700 text-white">
        <CardHeader>
          <div className="flex items-start gap-4">
            <div className="rounded-lg bg-white/10 p-3">
              <FileText className="h-8 w-8" />
            </div>
            <div>
              <CardTitle className="text-2xl font-bold text-white">
                {handout.title}
              </CardTitle>
              <div className="mt-1 flex items-center gap-2 text-sm text-blue-100">
                <Calendar className="h-4 w-4" />
                <span>Generated {formattedDate}</span>
              </div>
            </div>
          </div>
        </CardHeader>
      </Card>

      <DraftNotice />

      {/* Sections */}
      <div className="space-y-4">
        {handout.sections.map((section, index) => (
          <SectionCard
            key={section.id}
            section={section}
            defaultOpen={index === 0}
            onCitationClick={handleCitationClick}
          />
        ))}
      </div>

      {/* Citations */}
      <div ref={citationsRef}>
        <CitationsList citations={handout.citations} />
      </div>
    </div>
  );
}
