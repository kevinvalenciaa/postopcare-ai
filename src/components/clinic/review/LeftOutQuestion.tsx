import { Button } from '@/components/ui/button';
import { FocusedWarning } from '../FocusedWarning';

interface LeftOutQuestionProps {
  /** What the old table or list names, and no line does any more. */
  items: string[];
  onLeaveOut: (items: string[]) => void;
}

/** Asks before a change loses a part of a table or a list. Nothing is saved until then. */
export function LeftOutQuestion({ items, onLeaveOut }: LeftOutQuestionProps) {
  return (
    <FocusedWarning title="We found no line about this" about={items}>
      <p className="mt-1">
        Nothing was changed. Write a line for each item, or leave them out. If a line already says
        it in other words, choose “Leave them out”, too. A line that fewer patients would get doesn’t
        count.
      </p>
      <ul className="mt-3 list-disc pl-5 text-gray-900">
        {items.map((item) => (
          <li key={item} className="wrap-anywhere">
            {item}
          </li>
        ))}
      </ul>
      <Button
        type="button"
        variant="outline"
        className="mt-4 h-auto min-h-11 whitespace-normal text-gray-900"
        onClick={({ currentTarget: { form } }) => {
          if (form === null || form.reportValidity()) onLeaveOut(items);
        }}
      >
        Leave them out
      </Button>
    </FocusedWarning>
  );
}
