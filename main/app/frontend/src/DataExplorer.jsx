import { useMemo, useState } from "react";
import { Download, Search, ArrowUpDown } from "lucide-react";

const PAGE_SIZE = 15;

export default function DataExplorer({ crop, districts }) {
  const [query, setQuery] = useState("");
  const [clusterFilter, setClusterFilter] = useState("ALL");
  const [sortKey, setSortKey] = useState("mean_yield");
  const [sortAsc, setSortAsc] = useState(false);
  const [page, setPage] = useState(1);

  const clusters = useMemo(() => {
    const set = new Set((districts || []).map((d) => d.cluster));
    return Array.from(set).sort((a, b) => a - b);
  }, [districts]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return (districts || [])
      .filter((d) => {
        if (clusterFilter !== "ALL" && String(d.cluster) !== clusterFilter) return false;
        if (!q) return true;
        return (
          String(d["State Name"] || "").toLowerCase().includes(q) ||
          String(d["Dist Name"] || "").toLowerCase().includes(q) ||
          String(d.cluster_name || "").toLowerCase().includes(q)
        );
      })
      .sort((a, b) => {
        const va = a[sortKey] ?? 0;
        const vb = b[sortKey] ?? 0;
        if (typeof va === "string") {
          return sortAsc ? va.localeCompare(vb) : vb.localeCompare(va);
        }
        return sortAsc ? va - vb : vb - va;
      });
  }, [districts, query, clusterFilter, sortKey, sortAsc]);

  const totalPages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
  const currentPage = Math.min(page, totalPages);
  const rows = filtered.slice((currentPage - 1) * PAGE_SIZE, currentPage * PAGE_SIZE);

  const toggleSort = (key) => {
    if (sortKey === key) setSortAsc(!sortAsc);
    else {
      setSortKey(key);
      setSortAsc(false);
    }
    setPage(1);
  };

  const exportCsv = () => {
    if (!filtered.length) return;
    const cols = [
      "State Name",
      "Dist Name",
      "cluster",
      "cluster_name",
      "mean_yield",
      "detrended_yield_cv",
      "rain_mean",
      "temp_mean",
      "rain_yield_corr",
    ];
    const header = cols.join(",");
    const body = filtered
      .map((r) => cols.map((c) => `"${String(r[c] ?? "").replace(/"/g, '""')}"`).join(","))
      .join("\n");
    const blob = new Blob([`${header}\n${body}`], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `bda023_${crop.toLowerCase().replace(/\s+/g, "_")}_districts.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-5 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold text-slate-900">Data Explorer — {crop}</h2>
          <p className="text-xs text-slate-500">
            Showing {filtered.length} of {(districts || []).length} districts
          </p>
        </div>
        <button
          onClick={exportCsv}
          disabled={!filtered.length}
          className="inline-flex items-center gap-2 px-3 py-1.5 text-xs font-medium rounded-lg bg-slate-900 text-white hover:bg-slate-800 disabled:opacity-40"
        >
          <Download className="w-3.5 h-3.5" />
          Export CSV
        </button>
      </div>

      <div className="flex flex-wrap gap-3">
        <div className="relative flex-1 min-w-[220px]">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
          <input
            type="text"
            value={query}
            onChange={(e) => {
              setQuery(e.target.value);
              setPage(1);
            }}
            placeholder="Search state, district, or cluster..."
            className="w-full pl-9 pr-3 py-1.5 text-sm border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>
        <select
          value={clusterFilter}
          onChange={(e) => {
            setClusterFilter(e.target.value);
            setPage(1);
          }}
          className="text-sm border border-slate-300 rounded-lg px-3 py-1.5 bg-white"
        >
          <option value="ALL">All Clusters</option>
          {clusters.map((c) => (
            <option key={c} value={String(c)}>
              Cluster {c}
            </option>
          ))}
        </select>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-sm text-left border-collapse">
          <thead>
            <tr className="border-b border-slate-200 text-xs uppercase text-slate-500">
              {[
                ["State Name", "State"],
                ["Dist Name", "District"],
                ["cluster", "Cluster"],
                ["mean_yield", "Mean Yield (kg/ha)"],
                ["detrended_yield_cv", "Detrended CV"],
                ["rain_mean", "Mean Rain (mm)"],
                ["rain_yield_corr", "Rain-Yield Corr"],
              ].map(([key, label]) => (
                <th key={key} className="py-2.5 px-3 font-medium">
                  <button
                    onClick={() => toggleSort(key)}
                    className="inline-flex items-center gap-1 hover:text-slate-900"
                  >
                    {label}
                    <ArrowUpDown className="w-3 h-3" />
                  </button>
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {rows.length === 0 ? (
              <tr>
                <td colSpan={7} className="py-8 text-center text-slate-500">
                  No districts match your filter criteria.
                </td>
              </tr>
            ) : (
              rows.map((r, i) => (
                <tr key={`${r["State Code"]}-${r["Dist Code"]}-${i}`} className="hover:bg-slate-50">
                  <td className="py-2 px-3 text-slate-700">{r["State Name"]}</td>
                  <td className="py-2 px-3 font-medium text-slate-900">{r["Dist Name"]}</td>
                  <td className="py-2 px-3 text-slate-700">
                    C{r.cluster} ({r.cluster_name})
                  </td>
                  <td className="py-2 px-3 tabular-nums">{Number(r.mean_yield).toFixed(1)}</td>
                  <td className="py-2 px-3 tabular-nums">{Number(r.detrended_yield_cv).toFixed(3)}</td>
                  <td className="py-2 px-3 tabular-nums">{Number(r.rain_mean).toFixed(1)}</td>
                  <td className="py-2 px-3 tabular-nums">{Number(r.rain_yield_corr).toFixed(3)}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      <div className="flex items-center justify-between text-xs text-slate-600 pt-2">
        <span>
          Page {currentPage} of {totalPages}
        </span>
        <div className="flex gap-2">
          <button
            onClick={() => setPage((p) => Math.max(1, p - 1))}
            disabled={currentPage <= 1}
            className="px-3 py-1 rounded border border-slate-300 disabled:opacity-40 hover:bg-slate-50"
          >
            Previous
          </button>
          <button
            onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
            disabled={currentPage >= totalPages}
            className="px-3 py-1 rounded border border-slate-300 disabled:opacity-40 hover:bg-slate-50"
          >
            Next
          </button>
        </div>
      </div>
    </div>
  );
}
