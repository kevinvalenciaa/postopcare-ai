import { TestResults } from '@/types/testResults';
import { ExternalLink } from '../ExternalLink';
import { BlindTest } from './BlindTest';
import { DraftedLines } from './DraftedLines';
import { FalseAlarms } from './FalseAlarms';
import { NotTested } from './NotTested';
import { OneGuideTakes } from './OneGuideTakes';
import { OtherTests } from './OtherTests';
import { ResultsAtAGlance } from './ResultsAtAGlance';
import { SheetSorting } from './SheetSorting';

const RAW_RESULTS =
  'https://github.com/kevinvalenciaa/postopcare-ai/tree/main/src/backend/tests/evals';

export function HowWeTested({ results }: { results: TestResults }) {
  return (
    <article className="mx-auto max-w-4xl space-y-6">
      <header>
        <h1 className="text-2xl font-bold">How we tested</h1>
        <p className="mt-2 text-gray-700">
          What we tested, how, and what it missed, word for word. The tests compare texts. They
          can’t tell whether medical advice is right.
        </p>
      </header>
      <NotTested />
      <ResultsAtAGlance results={results} />
      <BlindTest blind={results.blind} />
      <FalseAlarms realGuides={results.realGuides} />
      <SheetSorting sheets={results.sheets} />
      <DraftedLines drafts={results.drafts} />
      <OneGuideTakes {...results.oneGuide} />
      <OtherTests sets={results.otherSets} />
      <p className="text-gray-700">
        <ExternalLink href={RAW_RESULTS}>The test texts and all results</ExternalLink> are in the
        repository. Asking the models again needs an OpenAI key.
      </p>
    </article>
  );
}
