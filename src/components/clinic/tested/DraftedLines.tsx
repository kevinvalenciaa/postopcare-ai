import { ComparedDrafts, DifferentLine } from '@/types/testResults';
import { inWords, outOf } from './numbers';
import { TestSection } from './TestSection';

export function DraftedLines({ drafts }: { drafts: ComparedDrafts }) {
  const { lines, different } = drafts;
  const found = different.filter(({ isFoundByTheCheck }) => isFoundByTheCheck);
  return (
    <TestSection id="drafts" title="Do drafts say what their sources say?" run={drafts.run}>
      <p>
        We compared {drafts.drafts} drafts from published pages, two for each surgery, with the
        passages beside their lines, one line at a time. {outOf(lines - different.length, lines)}{' '}
        lines said the same. Of the {inWords(different.length, 'line')} that didn’t, the check above
        found {found.length}.
      </p>
      <h3 className="font-semibold">The {inWords(different.length, 'line')} that said something else</h3>
      <ul className="space-y-4">
        {different.map((each, position) => (
          <li key={position} className="border-l-4 border-gray-300 pl-3">
            <LineAndPassage different={each} />
          </li>
        ))}
      </ul>
      <p className="text-sm text-gray-700">
        The command shows what was compared. The comparing itself has to be done again by reading.
      </p>
    </TestSection>
  );
}

function LineAndPassage({ different }: { different: DifferentLine }) {
  return (
    <>
      <p className="text-sm text-gray-700">{different.surgery}</p>
      <blockquote>“{different.line}”</blockquote>
      <p className="mt-2 text-sm text-gray-700">The passage:</p>
      <blockquote className="text-sm whitespace-pre-line">“{different.passage}”</blockquote>
      <p className="mt-2 text-sm font-medium">{different.why}</p>
    </>
  );
}
