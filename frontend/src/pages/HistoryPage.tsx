import { useEffect, useState } from 'react';
import api from '@/api/client';

interface HistoryEntry {
  date: string;
  line: string;
  machine: string;
  part: string;
  activity: string;
}

export default function HistoryPage() {
  const [entries, setEntries] = useState<HistoryEntry[]>([]);
  const [filterLine, setFilterLine] = useState('ALL');
  const [search, setSearch] = useState('');

  useEffect(() => {
    api.get('/history').then((r) => setEntries(r.data));
  }, []);

  const lines = [...new Set(entries.map((e) => e.line))];

  const filtered = entries.filter((e) => {
    if (filterLine !== 'ALL' && e.line !== filterLine) return false;
    if (search && !`${e.part} ${e.activity}`.toUpperCase().includes(search.toUpperCase())) return false;
    return true;
  });

  return (
    <div>
      <div className="flex justify-between items-center mb-6">
        <h2 className="text-2xl font-bold">📜 History Log</h2>
        <button onClick={() => window.print()} className="bg-slate-800 text-white px-4 py-2 rounded-lg font-semibold hover:bg-slate-900">
          🖨 Print
        </button>
      </div>

      <div className="bg-white rounded-2xl shadow-sm p-5 mb-6 flex gap-4 flex-wrap">
        <select value={filterLine} onChange={(e) => setFilterLine(e.target.value)} className="border rounded-lg p-2 flex-1 min-w-[150px]">
          <option value="ALL">All Lines</option>
          {lines.map((l) => <option key={l} value={l}>{l}</option>)}
        </select>
        <input
          type="text" placeholder="Search..."
          value={search} onChange={(e) => setSearch(e.target.value)}
          className="border rounded-lg p-2 flex-1 min-w-[200px]"
        />
      </div>

      <div className="bg-white rounded-2xl shadow-sm overflow-x-auto">
        <table className="w-full">
          <thead className="bg-slate-800 text-white sticky top-0">
            <tr>
              <th className="p-3 text-left">Date</th>
              <th className="p-3 text-left">Line</th>
              <th className="p-3 text-left">Machine</th>
              <th className="p-3 text-left">Part</th>
              <th className="p-3 text-left">Activity</th>
            </tr>
          </thead>
          <tbody>
            {filtered.map((e, i) => (
              <tr key={i} className="border-b hover:bg-slate-50">
                <td className="p-3"><span className="bg-slate-100 border px-2 py-1 rounded text-sm">{e.date}</span></td>
                <td className="p-3">{e.line}</td>
                <td className="p-3">{e.machine}</td>
                <td className="p-3">{e.part}</td>
                <td className="p-3">{e.activity}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
