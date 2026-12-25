import { TAG_CLASSES } from './labels';

interface TagProps {
  tone: keyof typeof TAG_CLASSES;
  children: React.ReactNode;
}

export function Tag({ tone, children }: TagProps) {
  return (
    <span className={`rounded-md px-2 py-0.5 text-sm font-medium ${TAG_CLASSES[tone]}`}>
      {children}
    </span>
  );
}
