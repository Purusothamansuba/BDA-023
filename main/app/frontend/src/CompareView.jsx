import { useMemo, useState } from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
  Legend,
} from "recharts";

export default function CompareView({ overview, crop, districts }) {
  const [distA, setDistA] = useState("");
  const [distB, setDistB] = useState("");

  const cropComparison = useMemo(() => {
    if (!overview?.crops) return [];
    return overview.crops.map((c) => ({
      crop: c.crop,
      mean_yield: c.mean_yield,
      mean_cv: Number((c.mean_cv * 100).toFixed(1)),
      silhouette: c.silhouette,
      n_districts: c.n_districts,
    }));
  }, [overview]);

  const sortedDistricts = useMemo(() => {
    return [...(districts || [])].sort((a, b) =>
      `${a["State Name"]} - ${a["Dist Name"]}`.localeCompare(`${b["State Name"]} - ${b["Dist Name"]}`)
    );
  }, [districts]);

  const selectedA = sortedDistricts.find(
    (d) => `${d["State Code"]}-${d["Dist Code"]}` === distA
  ) || sortedDistricts[0];
  const selectedB = sortedDistricts.find(
    (d) => `${d["State Code"]}-${d["Dist Code"]}` === distB
  ) || sortedDistricts[1];

  const districtPairData = useMemo(() => {
    if (!selectedA || !selectedB) return [];
    const nameA = `${selectedA["Dist Name"]} (${selectedA["State Name"]})`;
    const nameB = `${selectedB["Dist Name"]} (${selectedB["State Name"]})`;
    return [
      {
        metric: "Mean Yield (kg/ha)",
        [nameA]: Number(selectedA.mean_yield?.toFixed(1) || 0),
        [nameB]: Number(selectedB.mean_yield?.toFixed(1) || 0),
      },
      {
        metric: "Mean Rainfall (mm)",
        [nameA]: Number(selectedA.rain_mean?.toFixed(1) || 0),
        [nameB]: Number(selectedB.rain_mean?.toFixed(1) || 0),
      },
      {
        metric: "Detrended CV (%)",
        [nameA]: Number(((selectedA.detrended_yield_cv || 0) * 100).toFixed(1)),
        [nameB]: Number(((selectedB.detrended_yield_cv || 0) * 100).toFixed(1)),
      },
    ];
  }, [selectedA, selectedB]);

  const topYield = useMemo(() => {
    return [...(districts || [])]
      .sort((a, b) => (b.mean_yield || 0) - (a.mean_yield || 0))
      .slice(0, 5);
  }, [districts]);

  const mostStable = useMemo(() => {
    return [...(districts || [])]
      .filter((d) => d.detrended_yield_cv != null)
      .sort((a, b) => a.detrended_yield_cv - b.detrended_yield_cv)
      .slice(0, 5);
  }, [districts]);

  const stateSummary = useMemo(() => {
    const map = {};
    (districts || []).forEach((d) => {
      const st = d["State Name"];
      if (!st) return;
      if (!map[st]) map[st] = { state: st, count: 0, yieldSum: 0, rainSum: 0, cvSum: 0 };
      map[st].count += 1;
      map[st].yieldSum += Number(d.mean_yield || 0);
      map[st].rainSum += Number(d.rain_mean || 0);
      map[st].cvSum += Number(d.detrended_yield_cv || 0);
    });
    return Object.values(map)
      .map((s) => ({
        state: s.state,
        count: s.count,
        avgYield: (s.yieldSum / s.count).toFixed(1),
        avgRain: (s.rainSum / s.count).toFixed(1),
        avgCv: (s.cvSum / s.count).toFixed(3),
      }))
      .sort((a, b) => Number(b.avgYield) - Number(a.avgYield));
  }, [districts]);

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl border border-slate-200/90 shadow-xs p-5">
          <h3 className="text-sm font-bold text-slate-800 mb-3">Top 5 Highest-Yielding Districts ({crop})</h3>
          <div className="space-y-2">
            {topYield.map((d, idx) => (
              <div key={`top-${d["State Code"]}-${d["Dist Code"]}`} className="flex items-center justify-between text-xs py-1.5 border-b border-slate-100 last:border-0">
                <span className="font-medium text-slate-700">{idx + 1}. {d["Dist Name"]} ({d["State Name"]})</span>
                <span className="tabular-nums font-semibold text-emerald-700">{Number(d.mean_yield).toFixed(1)} kg/ha</span>
              </div>
            ))}
          </div>
        </div>
        <div className="bg-white rounded-xl border border-slate-200/90 shadow-xs p-5">
          <h3 className="text-sm font-bold text-slate-800 mb-3">Top 5 Most Stable Districts ({crop})</h3>
          <div className="space-y-2">
            {mostStable.map((d, idx) => (
              <div key={`stab-${d["State Code"]}-${d["Dist Code"]}`} className="flex items-center justify-between text-xs py-1.5 border-b border-slate-100 last:border-0">
                <span className="font-medium text-slate-700">{idx + 1}. {d["Dist Name"]} ({d["State Name"]})</span>
                <span className="tabular-nums font-semibold text-blue-700">CV {Number(d.detrended_yield_cv).toFixed(3)}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-5 space-y-4">
        <div>
          <h2 className="text-lg font-semibold text-slate-900">Cross-Crop Comparison</h2>
          <p className="text-xs text-slate-500">
            Comparing mean yield (kg/ha) and yield variability (Detrended CV %) across all 5 crops
          </p>
        </div>
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={cropComparison}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="crop" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend />
                <Bar dataKey="mean_yield" name="Mean Yield (kg/ha)" fill="#2563eb" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={cropComparison}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="crop" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend />
                <Bar dataKey="mean_cv" name="Detrended CV (%)" fill="#ea580c" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-5 space-y-4">
        <div>
          <h2 className="text-lg font-semibold text-slate-900">District-to-District Comparison ({crop})</h2>
          <p className="text-xs text-slate-500">Select two districts to compare yield, rainfall, and stability</p>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <select
            value={selectedA ? `${selectedA["State Code"]}-${selectedA["Dist Code"]}` : ""}
            onChange={(e) => setDistA(e.target.value)}
            className="text-sm border border-slate-300 rounded-lg px-3 py-2 bg-white"
          >
            {sortedDistricts.map((d) => (
              <option key={`a-${d["State Code"]}-${d["Dist Code"]}`} value={`${d["State Code"]}-${d["Dist Code"]}`}>
                {d["Dist Name"]} ({d["State Name"]}) — C{d.cluster}
              </option>
            ))}
          </select>
          <select
            value={selectedB ? `${selectedB["State Code"]}-${selectedB["Dist Code"]}` : ""}
            onChange={(e) => setDistB(e.target.value)}
            className="text-sm border border-slate-300 rounded-lg px-3 py-2 bg-white"
          >
            {sortedDistricts.map((d) => (
              <option key={`b-${d["State Code"]}-${d["Dist Code"]}`} value={`${d["State Code"]}-${d["Dist Code"]}`}>
                {d["Dist Name"]} ({d["State Name"]}) — C{d.cluster}
              </option>
            ))}
          </select>
        </div>

        {selectedA && selectedB && (
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={districtPairData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="metric" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend />
                <Bar
                  dataKey={`${selectedA["Dist Name"]} (${selectedA["State Name"]})`}
                  fill="#2563eb"
                  radius={[4, 4, 0, 0]}
                />
                <Bar
                  dataKey={`${selectedB["Dist Name"]} (${selectedB["State Name"]})`}
                  fill="#16a34a"
                  radius={[4, 4, 0, 0]}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>

      <div className="bg-white rounded-xl border border-slate-200/90 shadow-xs p-5 space-y-3">
        <div>
          <h2 className="text-lg font-semibold text-slate-900">State-Level Aggregation ({crop})</h2>
          <p className="text-xs text-slate-500">Average yield, rainfall, and detrended CV grouped by state</p>
        </div>
        <div className="max-h-72 overflow-y-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-slate-50 text-xs uppercase text-slate-500 sticky top-0">
              <tr>
                <th className="py-2 px-3">State</th>
                <th className="py-2 px-3">Districts</th>
                <th className="py-2 px-3">Avg Yield (kg/ha)</th>
                <th className="py-2 px-3">Avg Rainfall (mm)</th>
                <th className="py-2 px-3">Avg Detrended CV</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {stateSummary.map((s) => (
                <tr key={s.state} className="hover:bg-slate-50">
                  <td className="py-2 px-3 font-medium text-slate-900">{s.state}</td>
                  <td className="py-2 px-3 tabular-nums">{s.count}</td>
                  <td className="py-2 px-3 tabular-nums">{s.avgYield}</td>
                  <td className="py-2 px-3 tabular-nums">{s.avgRain}</td>
                  <td className="py-2 px-3 tabular-nums">{s.avgCv}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
