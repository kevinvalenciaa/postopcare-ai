import { titleInOneRow } from '@/lib/guideTitle';
import { Choices, GuideCopy, LineForSome } from '@/types/guideCopy';
import { LineList } from '../../patient/LineList';
import { Tag } from '../Tag';
import { OPTION_TEXTS } from '../audiences';

interface WhatChangesProps {
  choices: Choices;
  copy: GuideCopy;
}

/** Shows each line for some patients once: switched on, left out, or still there for everyone. */
export function WhatChanges({ choices, copy: { linesForSome, guide } }: WhatChangesProps) {
  const { applying, notApplying, reader } = choices;
  const leftOut = linesForSome.filter(({ option }) => notApplying.includes(option));
  const unanswered = linesForSome.filter(
    ({ option }) => !applying.includes(option) && !notApplying.includes(option)
  );
  const changesNothing = applying.length + leftOut.length === 0 && reader === 'patient';

  return (
    <div aria-live="polite" className="mt-3 space-y-5">
      {changesNothing && (
        <p className="text-gray-700">Nothing yet. This copy has every line of the guide.</p>
      )}
      {reader === 'helper' && (
        <Change title="New title">
          <p className="wrap-anywhere">“{titleInOneRow(reader, guide.operationName)}”</p>
        </Change>
      )}
      {applying.map((option) => (
        <Change
          key={option}
          title={OPTION_TEXTS[option].label}
          tag={<Tag tone="green">Added</Tag>}
        >
          <LineList lines={linesForSome.filter((line) => line.option === option).map(asAdded)} />
        </Change>
      ))}
      {leftOut.length > 0 && (
        <Change
          title="You said these don’t apply"
          tag={<Tag tone="amber">Left out</Tag>}
        >
          <LineList lines={leftOut} />
        </Change>
      )}
      {unanswered.length > 0 && (
        <Change title="Nobody answered, so these stay in" tag={<Tag tone="gray">Kept</Tag>}>
          <LineList lines={unanswered} />
        </Change>
      )}
    </div>
  );
}

/** The patient is one of those it is for, so it no longer says for whom it is. */
function asAdded(line: LineForSome) {
  return { ...line, condition: null };
}

interface ChangeProps {
  title: string;
  tag?: React.ReactNode;
  children: React.ReactNode;
}

function Change({ title, tag, children }: ChangeProps) {
  return (
    <div>
      <h3 className="mb-1 flex flex-wrap items-center gap-2 font-semibold">
        {title}
        {tag}
      </h3>
      {children}
    </div>
  );
}
