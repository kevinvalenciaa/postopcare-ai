/** The code of a copy, in the address of the patient page and of the screens that make one. */
export interface CopyParams {
  c?: string | string[];
}

/** Empty if the address has no code, or more than one. The copy then has every line. */
export function codeIn({ c }: CopyParams): string {
  return typeof c === 'string' ? c : '';
}

export function fitPath(id: string, code: string | null = null): string {
  return `/guides/${id}/fit${codeParam(code)}`;
}

export function handOverPath(id: string, code: string | null): string {
  return `/guides/${id}/hand-over${codeParam(code)}`;
}

function codeParam(code: string | null): string {
  return code === null ? '' : `?c=${encodeURIComponent(code)}`;
}
