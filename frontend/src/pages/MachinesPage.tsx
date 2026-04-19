import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import api from '@/api/client';

interface Machine {
  id: number;
  name: string;
  expired: boolean;
}

export default function MachinesPage() {
  const { lineName } = useParams<{ lineName: string }>();
  const [machines, setMachines] = useState<Machine[]>([]);
  const navigate = useNavigate();

  useEffect(() => {
    if (lineName) {
      api.get(`/lines/${encodeURIComponent(lineName)}/machines`).then((r) => setMachines(r.data));
    }
  }, [lineName]);

  return (
    <div>
      <h2 className="text-2xl font-bold mb-6">
        <button onClick={() => navigate('/lines')} className="mr-3 hover:opacity-70">⬅</button>
        Line: {lineName}
      </h2>
      <div className="flex flex-col gap-3">
        {machines.map((m) => (
          <button
            key={m.id}
            onClick={() => navigate(`/lines/${encodeURIComponent(lineName!)}/machines/${encodeURIComponent(m.name)}`)}
            className={`w-full text-left p-4 bg-white rounded-xl shadow-sm border transition-all font-semibold ${
              m.expired ? 'border-red-400 text-red-700' : 'hover:border-blue-400'
            }`}
          >
            ⚙️ {m.name} {m.expired && '⚠️'}
          </button>
        ))}
      </div>
    </div>
  );
}
