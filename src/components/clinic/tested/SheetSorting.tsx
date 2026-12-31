import { DifferentAdvice, Difference, SortedSheets, Tally } from '@/types/testResults';
import { inWords, outOf } from './numbers';
import { MoreQuotes, Quote } from './QuoteList';
import { ResultTable } from './ResultTable';
import { TestSection } from './TestSection';

/** By the names in tests/evals/sheets/score.py. */
const MISTAKES: Record<string, string> = {
  left_out: 'Advice that is in no line',
  help_lost: 'Reasons to get help that don’t say so',
  help_too_weak: 'Reasons to call 911 that only say to call the clinic',
  dont_lost: '“Don’ts” that read like something to do',
  words_lost: 'Advice that lost the words above it',
  shown_too_late: 'Advice that shows too late',
  ends_too_early: 'Advice that ends too early',
  help_too_urgent: 'Reasons to call the clinic that say to call 911',
  not_under_avoid: '“Don’ts” that keep their “don’t”, but aren’t under “Avoid”',
  under_avoid: 'Things to do that are under “Avoid”',
  other_group: 'Advice under another heading',
  other_topic: 'Advice filed under another topic',
  joined: 'Separate advice joined in one line',
  split: 'Advice split over two lines',
};

export function SheetSorting({ sheets }: { sheets: SortedSheets }) {
  const { pastes, texts, differences } = sheets;
  return (
    <TestSection id="sorting" title="Is a pasted sheet sorted right?" run={sheets.run}>
      <p>
        We pasted {texts} made-up texts {pastes} times each: {sheets.sheets} recovery sheets and a
        soup recipe. Some sheets have tables, blanks, lost bullets or page breaks. Then we compared
        each draft with a list of where every piece of advice belongs, and on which days. The
        counts are for all pastes together.
      </p>
      <ResultTable
        caption="Pieces of advice after sorting"
        columns={['', 'Pieces', 'Seriously wrong', 'To write out']}
        rows={[
          { name: 'All advice', cells: cellsFor(sheets.advice) },
          { name: 'Reasons to get help', cells: cellsFor(sheets.reasonsToGetHelp) },
          { name: '“Don’ts”', cells: cellsFor(sheets.donts) },
        ]}
      />
      <p>
        “Seriously wrong” is advice that is missing, that lost its “don’t”, its “call us” or the
        words above it, or that shows on the wrong days. “To write out” is what the app isn’t sure
        about, such as a table. The clinician has to put it into words before the guide can be
        approved.
      </p>
      <p>
        The app told {outOf(sheets.recognizedRight, texts)} texts right, recovery sheet or not, in
        every paste. {outOf(sheets.sortedTheSame, sheets.sheets)} sheets came out the same{' '}
        {pastes} times.
      </p>
      <h3 className="font-semibold">What it got wrong</h3>
      <div className="space-y-1">
        {differences.map((difference) => (
          <MoreQuotes
            key={difference.mistake}
            title={`${MISTAKES[difference.mistake]}: ${inWords(difference.times, 'time')}`}
            quotes={difference.examples.map((advice) => asQuote(advice, difference, pastes))}
          />
        ))}
      </div>
    </TestSection>
  );
}

function cellsFor({ pieces, seriouslyWrong, toWriteOut }: Tally) {
  return [pieces.toLocaleString('en-US'), seriouslyWrong, toWriteOut];
}

function asQuote(different: DifferentAdvice, { mistake }: Difference, pastes: number): Quote {
  const { surgery, advice, standsUnder, times } = different;
  const isAboutTheHeading = mistake !== 'other_topic' && standsUnder;
  const where = isAboutTheHeading ? `Now under “${standsUnder}”, in` : 'In';
  return { surgery, lines: [advice], note: `${where} ${times} of ${pastes} pastes.` };
}
