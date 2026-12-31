import { FalseAlarm, RealGuides } from '@/types/testResults';
import { inWords } from './numbers';
import { MoreQuotes, Quote, QuoteList } from './QuoteList';
import { ResultTable } from './ResultTable';
import { TestSection } from './TestSection';

export function FalseAlarms({ realGuides }: { realGuides: RealGuides }) {
  const { guides, falseAlarms, mostFalseAlarmsInOneGuide, eachFalseAlarm, missed } = realGuides;
  return (
    <TestSection id="false-alarms" title="How often is the check wrong?" run={realGuides.run}>
      <p>
        We ran it on {guides} guides like those the app really makes: {realGuides.sheets} from
        made-up sheets and {realGuides.drafts} drafted from published pages. Someone who has to
        click away many pointless findings soon clicks away a real one too.
      </p>
      <ResultTable
        caption="False alarms on guides like real ones"
        columns={['Found by', 'False alarms', 'Most in one guide']}
        rows={[
          { name: 'AI', cells: [falseAlarms.byAi, mostFalseAlarmsInOneGuide.byAi] },
          { name: 'Rules', cells: [falseAlarms.byRules, mostFalseAlarmsInOneGuide.byRules] },
        ]}
      />
      <p>The AI also had {inWords(realGuides.rightFindingsByAi, 'finding')} that were right.</p>
      <h3 className="font-semibold">The AI’s false alarms</h3>
      <QuoteList quotes={eachFalseAlarm.byAi.map(asQuote)} />
      <MoreQuotes title="The rules’ false alarms" quotes={eachFalseAlarm.byRules.map(asQuote)} />
      <p>
        We know of {realGuides.mistakes} mistakes in these guides, and the check found{' '}
        {realGuides.caught}. An earlier check had found most of them first, so this says less than
        the test above.
      </p>
      <MoreQuotes
        title={`The ${inWords(missed.length, 'mistake')} it missed here`}
        quotes={missed.map(({ why, ...quote }) => ({ ...quote, note: why }))}
      />
    </TestSection>
  );
}

function asQuote({ says, ...quote }: FalseAlarm): Quote {
  return { ...quote, note: `The check said: ${says}` };
}
