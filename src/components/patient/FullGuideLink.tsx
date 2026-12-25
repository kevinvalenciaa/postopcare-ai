import { BookOpen } from 'lucide-react';
import { outlineButtonClass } from './buttonStyles';

export function FullGuideLink() {
  return (
    <a href="#guide" className={outlineButtonClass}>
      <BookOpen className="h-4 w-4" aria-hidden />
      Full guide
    </a>
  );
}
