interface TapProps {
  type: 'checkbox' | 'radio';
  /** The same for all radio buttons of one question. */
  name?: string;
  label: string;
  /** Why it can't be chosen, or what it does. */
  note?: string | false;
  isChosen: boolean;
  isOff?: boolean;
  onChange: () => void;
}

/** One choice. These screens have no field to type in, so no name can end up in a copy. */
export function Tap({ type, name, label, note, isChosen, isOff = false, onChange }: TapProps) {
  return (
    <label className="flex min-h-12 cursor-pointer items-start gap-3 rounded-lg border border-gray-300 px-4 py-3 has-checked:border-blue-700 has-checked:bg-blue-50 has-disabled:cursor-not-allowed has-disabled:border-dashed has-disabled:bg-gray-100 has-disabled:text-gray-600">
      <input
        type={type}
        name={name}
        className="mt-0.5 h-5 w-5 shrink-0 accent-blue-700"
        checked={isChosen}
        disabled={isOff}
        onChange={onChange}
      />
      <span>
        <span className="block font-semibold">{label}</span>
        {note && <span className="block text-sm">{note}</span>}
      </span>
    </label>
  );
}
