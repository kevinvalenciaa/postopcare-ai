import { TestResults } from '@/types/testResults';
import { goalVerdict, mistakesToFind } from './goal';
import { inWords, withPercent } from './numbers';
import { QuoteList } from './QuoteList';
import { ResultTable } from './ResultTable';
import { TestSection } from './TestSection';

export function BlindTest({ blind }: { blind: TestResults['blind'] }) {
  const { guides, mistakes, caught, caughtByRules, missed, falseAlarms, goalPercent } = blind;
  return (
    <TestSection id="blind" title="Does the check find mistakes?" run={blind.run}>
      <p>
        We planted {mistakes} mistakes in {guides} made-up guides: lines that say something else
        than their sheet or page, that contradict each other, or that are too vague to follow. The
        author had seen neither our rules nor what we tell the AI. We did change our newest rule,
        which asks about warning signs that a line leaves out, after running an early version of it
        on these guides, so they were not new to it.
      </p>
      <ResultTable
        caption="Planted mistakes found"
        columns={['Checked by', 'Mistakes found']}
        rows={[
          { name: 'Rules alone', cells: [withPercent(caughtByRules, mistakes)] },
          { name: 'Rules and AI', cells: [<b key="both">{withPercent(caught, mistakes)}</b>] },
          { name: 'Our goal', cells: [`${mistakesToFind(blind)} of ${mistakes} (${goalPercent}%)`] },
        ]}
      />
      <p>
        <b>{goalVerdict(blind)}</b> The AI answers a little differently each time, so another run can
        find one more or one less.
      </p>
      {missed.length > 0 && (
        <>
          <h3 className="font-semibold">The {inWords(missed.length, 'mistake')} it missed</h3>
          <QuoteList quotes={missed.map(({ why, ...quote }) => ({ ...quote, note: why }))} />
        </>
      )}
      <p>
        It also raised {inWords(falseAlarms.byRules + falseAlarms.byAi, 'false alarm')} here,{' '}
        {falseAlarms.byRules} by the rules and {falseAlarms.byAi} by the AI. These guides hold
        wordings that the app doesn’t let through when it makes a guide. The next test counts false
        alarms on guides like real ones.
      </p>
    </TestSection>
  );
}
