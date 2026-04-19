import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import api from '@/api/client';

interface Line {
  id: number;
  name: string;
}

export default function LinesPage() {
  const [lines, setLines] = useState<Line[]>([]);
  const navigate = useNavigate();

  useEffect(() => {
    api.get('/lines').then((r) => setLines(r.data));
  }, []);

  return (
    <div>
      <h2 className="text-2xl font-bold mb-6">🏭 Production Lines</h2>
      <div className="flex flex-col gap-3">
        {lines.map((l) => (
          <button
            key={l.id}
            onClick={() => navigate(`/lines/${encodeURIComponent(l.name)}`)}
            className="w-full text-left p-4 bg-white rounded-xl shadow-sm border hover:border-blue-400 hover:shadow-md transition-all font-semibold"
          >
            📍 {l.name}
          </button>
        ))}
      </div>
    </div>
  );
}
