import { TestResults } from '@/types/testResults';
import { goalVerdict } from './goal';
import { inWords, outOf } from './numbers';

interface Headline {
  href: string;
  figure: string;
  text: string;
}

export function ResultsAtAGlance({ results }: { results: TestResults }) {
  return (
    <section aria-labelledby="at-a-glance">
      <h2 id="at-a-glance" className="text-xl font-semibold">
        Results at a glance
      </h2>
      <ul className="mt-3 grid gap-3 sm:grid-cols-2">
        {headlinesOf(results).map(({ href, figure, text }) => (
          <li key={href} className="rounded-xl border bg-white p-4 shadow-sm">
            <a href={href} className="text-2xl font-bold text-blue-800 underline">
              {figure}
            </a>
            <p className="mt-1 text-gray-700">{text}</p>
          </li>
        ))}
      </ul>
    </section>
  );
}

function headlinesOf({ blind, realGuides, sheets, drafts, oneGuide }: TestResults): Headline[] {
  const { pieces, seriouslyWrong } = sheets.reasonsToGetHelp;
  const { fromASheet, fromPages } = oneGuide;
  return [
    {
      href: '#blind',
      figure: outOf(blind.caught, blind.mistakes),
      text: `planted mistakes found before approval. ${goalVerdict(blind)}`,
    },
    {
      href: '#false-alarms',
      figure: inWords(realGuides.falseAlarms.byAi, 'false alarm'),
      text: `by the AI check on ${realGuides.guides} guides like real ones, never more than ${realGuides.mostFalseAlarmsInOneGuide.byAi} in a guide.`,
    },
    {
      href: '#sorting',
      figure: outOf(pieces - seriouslyWrong, pieces),
      text: `reasons to get help still said so after ${sheets.sheets} pasted sheets were sorted ${sheets.pastes} times each.`,
    },
    {
      href: '#drafts',
      figure: outOf(drafts.lines - drafts.different.length, drafts.lines),
      text: 'drafted lines said what the published passage beside them says.',
    },
    {
      href: '#one-guide',
      figure: `${fromASheet.seconds.middle} to ${fromPages.seconds.middle} seconds`,
      text: `and ${fromASheet.cents.middle} to ${fromPages.cents.middle} cents for a typical guide.`,
    },
  ];
}
