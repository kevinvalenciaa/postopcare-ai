import { ReactNode } from 'react';

interface GoesOnBelowHeadingProps {
  heading: ReactNode;
  children: ReactNode;
}

/**
 * Where headings repeat, this can go on on the next page with its heading above it again: "drive"
 * must never stand there without its "Do not:". The heading is a table header there, because those
 * are what a browser repeats.
 */
export function GoesOnBelowHeading({ heading, children }: GoesOnBelowHeadingProps) {
  return (
    <div className="headings-repeat:table headings-repeat:w-full">
      <div className="break-after-avoid headings-repeat:table-header-group headings-repeat:break-inside-avoid">
        {heading}
      </div>
      {children}
    </div>
  );
}
