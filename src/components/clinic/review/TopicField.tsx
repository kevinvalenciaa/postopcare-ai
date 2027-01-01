import { Topic } from '@/types/clinicGuide';
import { inputClass, labelClass } from '../fieldStyles';
import { TOPIC_LABELS } from './labels';

interface TopicFieldProps {
  value: Topic;
  onChange: (topic: Topic) => void;
}

export function TopicField({ value, onChange }: TopicFieldProps) {
  return (
    <label className={`${labelClass} mt-4`}>
      Topic
      <select
        className={inputClass}
        value={value}
        onChange={(event) => onChange(event.target.value as Topic)}
      >
        {Object.entries(TOPIC_LABELS).map(([topic, name]) => (
          <option key={topic} value={topic}>
            {name}
          </option>
        ))}
      </select>
    </label>
  );
}
