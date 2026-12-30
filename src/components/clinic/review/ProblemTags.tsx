import { Problem } from '@/types/clinicGuide';
import { Tag } from '../Tag';
import { PROBLEM_KINDS } from './labels';

/** What kind of problem it is, and whether a rule or an AI model found it. */
export function ProblemTags({ problem: { kind, aiFinding } }: { problem: Problem }) {
  const { label, tone } = PROBLEM_KINDS[kind];
  return (
    <p className="flex flex-wrap gap-2">
      <Tag tone={tone}>{label}</Tag>
      {aiFinding && <Tag tone="violet">Found by AI</Tag>}
    </p>
  );
}
