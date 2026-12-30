import { SOURCE_TEXTS, SourceName } from './sources';

interface SourceChoiceProps {
  chosen: SourceName;
  onChoose: (source: SourceName) => void;
}

export function SourceChoice({ chosen, onChoose }: SourceChoiceProps) {
  return (
    <fieldset>
      <legend className="text-lg font-semibold">What should the guide be made from?</legend>
      <div className="mt-3 space-y-2">
        {(Object.keys(SOURCE_TEXTS) as SourceName[]).map((source) => (
          <label
            key={source}
            className="flex cursor-pointer items-start gap-3 rounded-lg border border-gray-300 px-4 py-3 has-checked:border-blue-700 has-checked:bg-blue-50"
          >
            <input
              type="radio"
              name="source"
              className="mt-0.5 h-5 w-5 shrink-0 accent-blue-700"
              checked={source === chosen}
              onChange={() => onChoose(source)}
            />
            <span>
              <span className="block font-semibold">{SOURCE_TEXTS[source].label}</span>
              <span className="block text-sm text-gray-700">{SOURCE_TEXTS[source].hint}</span>
            </span>
          </label>
        ))}
      </div>
    </fieldset>
  );
}
