import { OneGuide } from '@/types/testResults';
import { inWords } from './numbers';
import { ResultTable } from './ResultTable';
import { TestSection } from './TestSection';

export function OneGuideTakes({ fromASheet, fromPages }: Record<'fromASheet' | 'fromPages', OneGuide>) {
  return (
    <TestSection id="one-guide" title="What does one guide cost, and how long does it take?">
      <ResultTable
        caption="Time and cost of one guide"
        columns={['Made from', 'Typical', 'Most']}
        rows={[
          { name: 'A pasted sheet', cells: cellsFor(fromASheet) },
          { name: 'Published pages', cells: cellsFor(fromPages) },
        ]}
      />
      <p>
        This adds up the requests in the tests above, for {fromASheet.guides} sheets and{' '}
        {fromPages.guides} drafts: sorting or drafting, and the AI check. “Typical” is the one in
        the middle. The longest sheet is a booklet of several pages. The cost is at OpenAI’s prices
        on the day of the tests, without discounts. The sample sheet and the example guides cost
        nothing.
      </p>
    </TestSection>
  );
}

function cellsFor({ seconds, cents }: OneGuide) {
  return [timeAndCost(seconds.middle, cents.middle), timeAndCost(seconds.most, cents.most)];
}

function timeAndCost(seconds: number, cents: number) {
  return `${inWords(seconds, 'second')}, ${inWords(cents, 'cent')}`;
}
