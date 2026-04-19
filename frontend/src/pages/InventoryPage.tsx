import { useEffect, useState } from 'react';
import { useAuthStore } from '@/stores/auth';
import api from '@/api/client';

interface Part {
  part_no: string;
  part_name: string;
  supplier: string | null;
  shelf: string | null;
  total: number;
  unit_cost: number;
  inv_value: string;
  reorder_limit: number;
  status_icon: string;
  attachments: string | null;
}

interface InventoryData {
  items: Part[];
  grand_total: string;
}

export default function InventoryPage() {
  const [data, setData] = useState<InventoryData | null>(null);
  const [search, setSearch] = useState('');
  const [selected, setSelected] = useState<string | null>(null);
  const [qty, setQty] = useState(1);
  const [showAdd, setShowAdd] = useState(false);
  const { role, hasPermission } = useAuthStore();

  const load = () => {
    api.get('/parts').then((r) => setData(r.data));
  };

  useEffect(load, []);

  const updateStock = async (action: 'receive' | 'use') => {
    if (!selected) return alert('Select a part first!');
    await api.patch(`/parts/${selected}/stock`, { action, qty });
    load();
  };

  const addPart = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    await api.post('/parts', {
      part_no: fd.get('part_no'),
      part_name: fd.get('part_name'),
      supplier: fd.get('supplier'),
      shelf: fd.get('shelf'),
      qty_received: Number(fd.get('qty_received')) || 1,
      qty_reorder: Number(fd.get('qty_reorder')) || 0,
      unit_cost: Number(fd.get('unit_cost')) || 0,
    });
    setShowAdd(false);
    load();
  };

  const filtered = data?.items.filter((p) => {
    const s = search.toUpperCase();
    return `${p.part_no} ${p.part_name} ${p.shelf}`.toUpperCase().includes(s);
  }) ?? [];

  return (
    <div>
      <div className="flex justify-between items-end mb-6">
        <div>
          <h2 className="text-2xl font-bold">📦 Spare Parts</h2>
          {data && (
            <span className="inline-block mt-2 bg-blue-50 text-blue-700 px-5 py-2 rounded-full font-bold border border-blue-300">
              Stock Value: {data.grand_total}
            </span>
          )}
        </div>
        {hasPermission('inventory:write') && (
          <div className="flex gap-2 items-center">
            {role === 'MANAGER' && (
              <button onClick={() => setShowAdd(true)} className="bg-blue-600 text-white px-4 py-2 rounded-lg font-bold hover:bg-blue-700">
                + ADD NEW
              </button>
            )}
            <input
              type="number" min={1} value={qty}
              onChange={(e) => setQty(Number(e.target.value))}
              className="border rounded-lg p-2 w-20"
            />
            <button onClick={() => updateStock('receive')} className="bg-green-600 text-white px-4 py-2 rounded-lg font-bold hover:bg-green-700">ADD</button>
            <button onClick={() => updateStock('use')} className="bg-red-600 text-white px-4 py-2 rounded-lg font-bold hover:bg-red-700">SUB</button>
          </div>
        )}
      </div>

      <div className="bg-white rounded-2xl shadow-sm p-4 mb-6">
        <input
          type="text" placeholder="Search Part No, Name or Shelf..."
          value={search} onChange={(e) => setSearch(e.target.value)}
          className="w-full border rounded-lg p-3 text-lg"
        />
      </div>

      <div className="bg-white rounded-2xl shadow-sm overflow-x-auto">
        <table className="w-full min-w-[900px]">
          <thead className="bg-slate-800 text-white">
            <tr>
              <th className="p-3 text-left">Status</th>
              <th className="p-3 text-left">Part No.</th>
              <th className="p-3 text-left">Description</th>
              <th className="p-3 text-left">Shelf</th>
              <th className="p-3 text-left">Stock</th>
              <th className="p-3 text-left">Unit Cost</th>
              <th className="p-3 text-left">Value</th>
              <th className="p-3 text-left">Doc</th>
            </tr>
          </thead>
          <tbody>
            {filtered.map((p) => (
              <tr
                key={p.part_no}
                onClick={() => setSelected(p.part_no)}
                className={`cursor-pointer border-l-4 transition-all hover:bg-slate-50 ${
                  selected === p.part_no ? 'bg-blue-50 border-blue-500' : 'border-transparent'
                }`}
              >
                <td className="p-3 text-center text-xl">{p.status_icon}</td>
                <td className="p-3 font-bold">{p.part_no}</td>
                <td className="p-3">
                  <div className="font-bold">{p.part_name}</div>
                  <div className="text-sm text-slate-400">{p.supplier}</div>
                </td>
                <td className="p-3"><span className="bg-slate-100 border px-2 py-1 rounded text-sm">{p.shelf}</span></td>
                <td className="p-3 font-bold text-lg">{p.total}</td>
                <td className="p-3">A${p.unit_cost.toFixed(2)}</td>
                <td className="p-3 text-blue-600 font-bold">{p.inv_value}</td>
                <td className="p-3 text-center">
                  {p.attachments ? (
                    <a href={p.attachments} target="_blank" rel="noreferrer" className="text-red-500 text-xl hover:text-red-700">📄</a>
                  ) : (
                    <span className="opacity-25">—</span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Add Part Modal */}
      {showAdd && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
          <div className="bg-white rounded-2xl p-6 w-full max-w-md shadow-2xl">
            <h3 className="text-lg font-bold mb-4">Add New Spare Part</h3>
            <form onSubmit={addPart} className="flex flex-col gap-3">
              <input name="part_no" placeholder="Part No. *" required className="border rounded-lg p-2" />
              <input name="part_name" placeholder="Part Name *" required className="border rounded-lg p-2" />
              <input name="supplier" placeholder="Supplier" className="border rounded-lg p-2" />
              <input name="shelf" placeholder="Shelf" className="border rounded-lg p-2" />
              <div className="grid grid-cols-3 gap-2">
                <input name="qty_received" type="number" defaultValue={1} placeholder="Qty" className="border rounded-lg p-2" />
                <input name="qty_reorder" type="number" defaultValue={0} placeholder="Reorder" className="border rounded-lg p-2" />
                <input name="unit_cost" type="number" step="0.01" defaultValue={0} placeholder="Cost" className="border rounded-lg p-2" />
              </div>
              <div className="flex gap-2 mt-2">
                <button type="button" onClick={() => setShowAdd(false)} className="flex-1 bg-slate-200 py-2 rounded-lg font-semibold">Cancel</button>
                <button type="submit" className="flex-1 bg-blue-600 text-white py-2 rounded-lg font-semibold hover:bg-blue-700">Save</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
