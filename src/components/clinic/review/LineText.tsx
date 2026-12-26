/** What a line says. A table that stayed whole has a tab between its cells and a row on each line. */
export function LineText({ text }: { text: string }) {
  if (!text.includes('\t')) return <span className="whitespace-pre-wrap">{text}</span>;

  const rows = text.split('\n').map((row) => row.split('\t'));
  const columnCount = Math.max(...rows.map((cells) => cells.length));
  return (
    <table className="my-1 border-collapse">
      <tbody>
        {rows.map((cells, row) => (
          <tr key={row}>
            {Array.from({ length: columnCount }, (_, column) => (
              <td key={column} className="border border-gray-300 px-2 py-1 align-top">
                {cells[column]}
              </td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  );
}
