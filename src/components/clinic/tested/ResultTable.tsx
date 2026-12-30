interface ResultTableProps {
  caption: string;
  columns: string[];
  rows: { name: string; cells: React.ReactNode[] }[];
}

export function ResultTable({ caption, columns, rows }: ResultTableProps) {
  return (
    <table className="w-full text-left">
      <caption className="sr-only">{caption}</caption>
      <thead className="text-sm text-gray-700">
        <tr>
          {columns.map((column) => (
            <th key={column} scope="col" className="py-2 pr-3 align-bottom font-medium">
              {column}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {rows.map(({ name, cells }) => (
          <tr key={name} className="border-t align-top">
            <th scope="row" className="py-2 pr-3 font-medium">
              {name}
            </th>
            {cells.map((cell, position) => (
              <td key={columns[position + 1]} className="py-2 pr-3 tabular-nums">
                {cell}
              </td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  );
}
