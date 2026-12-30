import { cn } from '@/lib/utils';

/** A white box with a border, for one part of a clinician's screen. */
export function Panel({ className, ...props }: React.ComponentProps<'section'>) {
  return <section className={cn('rounded-xl border bg-white p-5 shadow-sm', className)} {...props} />;
}
