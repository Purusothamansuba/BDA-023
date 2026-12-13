import { useEffect, useRef, useState } from "react";
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid,
  LineChart, Line, ScatterChart, Scatter, Legend, Cell
} from "recharts";
import { LayoutDashboard, Map, Sprout, CloudRain, Search, GitCompare, Table, FileDown } from "lucide-react";
import IndiaMap from "./IndiaMap";
import CompareView from "./CompareView";
import DataExplorer from "./DataExplorer";

const COLORS = ["#2563eb", "#16a34a", "#ea580c", "#9333ea", "#dc2626", "#0891b2"];
const CROPS = ["RICE", "CHICKPEA", "GROUNDNUT", "PEARL MILLET", "SUGARCANE"];

const NAV = [
  { id: "overview", label: "Overview", icon: LayoutDashboard },
  { id: "geography", label: "Geography", icon: Map },
  { id: "crops", label: "Crops", icon: Sprout },
  { id: "climate", label: "Climate", icon: CloudRain },
  { id: "districts", label: "Districts", icon: Search },
  { id: "compare", label: "Compare", icon: GitCompare },
  { id: "explorer", label: "Data Explorer", icon: Table },
];

export default function App() {
  const [page, setPage] = useState("overview");
  const [mapDistrict, setMapDistrict] = useState(null);
  const mapDetailRef = useRef(null);
  const [crop, setCrop] = useState("RICE");
  const [overview, setOverview] = useState(null);
  const [cropData, setCropData] = useState(null);
  const [climateData, setClimateData] = useState(null);
  const [districtsList, setDistrictsList] = useState([]);
  const [selectedDist, setSelectedDist] = useState(null);
  const [distDetail, setDistDetail] = useState(null);
  const [clusterFilter, setClusterFilter] = useState("ALL");
  const [stateFilter, setStateFilter] = useState("ALL");
  const [startYear, setStartYear] = useState(1990);
  const [endYear, setEndYear] = useState(2015);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (mapDistrict && mapDetailRef.current) {
      mapDetailRef.current.scrollIntoView({ behavior: "smooth", block: "nearest" });
    }
  }, [mapDistrict]);

  useEffect(() => {
    fetch("/api/overview")
      .then((r) => {
        if (!r.ok) throw new Error("Failed to load overview");
        return r.json();
      })
      .then(setOverview)
      .catch((e) => setError(e.message));
  }, []);

  useEffect(() => {
    setClusterFilter("ALL");
    setStateFilter("ALL");
    setMapDistrict(null);
    fetch(`/api/crops/${encodeURIComponent(crop)}`).then((r) => r.json()).then(setCropData);
    fetch(`/api/climate/${encodeURIComponent(crop)}`).then((r) => r.json()).then(setClimateData);
    fetch(`/api/districts?crop=${encodeURIComponent(crop)}`)
      .then((r) => r.json())
      .then((list) => {
        setDistrictsList(list);
        if (list.length > 0) setSelectedDist(list[0]);
      });
  }, [crop]);

  useEffect(() => {
    if (!selectedDist) return;
    fetch(`/api/districts/${encodeURIComponent(crop)}/${selectedDist["State Code"]}/${selectedDist["Dist Code"]}`)
      .then((r) => r.json())
      .then(setDistDetail);
  }, [crop, selectedDist]);

  return (
    <div className="min-h-screen flex flex-col">
      <header className="bg-slate-950 text-white px-6 py-4 border-b border-slate-800/80 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-emerald-500/15 border border-emerald-400/30 flex items-center justify-center text-emerald-400 font-bold text-sm">
            B23
          </div>
          <div>
            <h1 className="text-lg font-bold tracking-tight text-white">Yield Stability Segmentation</h1>
            <p className="text-xs text-slate-400">ICRISAT · IMD · NASA POWER (1990–2015) · Spark MLlib K-Means</p>
          </div>
        </div>
        <div className="flex items-center gap-2.5 bg-slate-900/90 px-3 py-1.5 rounded-xl border border-slate-800">
          <span className="text-xs font-medium text-slate-400">Active Crop</span>
          <select
            value={crop}
            onChange={(e) => setCrop(e.target.value)}
            className="bg-slate-800 text-emerald-300 font-semibold text-xs rounded-lg px-2.5 py-1 border border-slate-700 focus:outline-none focus:ring-2 focus:ring-emerald-500/50"
          >
            {CROPS.map((c) => <option key={c} value={c}>{c}</option>)}
          </select>
        </div>
      </header>

      <nav className="bg-white/95 backdrop-blur border-b border-slate-200/80 px-6 flex gap-1.5 overflow-x-auto sticky top-0 z-20">
        {NAV.map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            onClick={() => setPage(id)}
            className={`flex items-center gap-2 px-3.5 py-3 text-sm font-semibold border-b-2 transition-colors whitespace-nowrap ${page === id ? "border-emerald-600 text-emerald-700" : "border-transparent text-slate-500 hover:text-slate-900"
              }`}
          >
            <Icon className="w-4 h-4" />
            {label}
          </button>
        ))}
      </nav>

      <main className="flex-1 p-6 max-w-7xl w-full mx-auto space-y-6">
        {error && (
          <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg text-sm">
            {error} — Ensure the FastAPI backend is running on port 8000.
          </div>
        )}
        {page === "overview" && overview && (
          <div className="space-y-6">
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <KpiCard title="Districts Analyzed" value={overview.total_districts} />
              <KpiCard title="Crops Analyzed" value={overview.total_crops} />
              <KpiCard title="Identified Clusters" value={overview.total_clusters} />
              <KpiCard title="Avg Detrended CV" value={overview.avg_yield_cv} sub={`Most stable: ${overview.most_stable_crop}`} />
            </div>

            <div className="grid md:grid-cols-2 gap-6">
              <Card title="Comparative Yield Stability (Mean Detrended CV)">
                <ResponsiveContainer width="100%" height={280}>
                  <BarChart data={overview.crops}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="crop" tick={{ fontSize: 12 }} />
                    <YAxis />
                    <Tooltip />
                    <Bar dataKey="mean_cv" fill="#2563eb" name="Mean Detrended CV" />
                  </BarChart>
                </ResponsiveContainer>
              </Card>

              <Card title="Crop-Wise Silhouette & K">
                <ResponsiveContainer width="100%" height={280}>
                  <BarChart data={overview.crops}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="crop" tick={{ fontSize: 12 }} />
                    <YAxis domain={[0, 0.7]} />
                    <Tooltip />
                    <Bar dataKey="silhouette" fill="#16a34a" name="Silhouette Score" />
                  </BarChart>
                </ResponsiveContainer>
              </Card>
            </div>
          </div>
        )}

        {page === "crops" && cropData && (
          <div className="space-y-6">
            <div className="grid grid-cols-3 gap-4">
              <KpiCard title={`${cropData.crop} Optimal K`} value={cropData.optimal_k} />
              <KpiCard title="Silhouette Score" value={cropData.silhouette} />
              <KpiCard title="WSSSE" value={cropData.wssse} />
            </div>

            <div className="grid md:grid-cols-2 gap-6">
              <Card title="Elbow Curve (WSSSE)">
                <ResponsiveContainer width="100%" height={250}>
                  <LineChart data={cropData.k_curve}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="k" />
                    <YAxis />
                    <Tooltip />
                    <Line type="monotone" dataKey="WSSSE" stroke="#2563eb" strokeWidth={2} />
                  </LineChart>
                </ResponsiveContainer>
              </Card>
              <Card title="Silhouette Score by K">
                <ResponsiveContainer width="100%" height={250}>
                  <LineChart data={cropData.k_curve}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="k" />
                    <YAxis />
                    <Tooltip />
                    <Line type="monotone" dataKey="Silhouette" stroke="#ea580c" strokeWidth={2} />
                  </LineChart>
                </ResponsiveContainer>
              </Card>
            </div>

            <Card title="Cluster Profiles">
              <div className="overflow-x-auto">
                <table className="w-full text-sm text-left">
                  <thead className="bg-slate-100 text-slate-700">
                    <tr>
                      <th className="p-2">Cluster</th>
                      <th className="p-2">Name</th>
                      <th className="p-2">Districts</th>
                      <th className="p-2">Mean Yield</th>
                      <th className="p-2">Detrended CV</th>
                      <th className="p-2">Rain-Yield Corr</th>
                      <th className="p-2">Top States</th>
                    </tr>
                  </thead>
                  <tbody>
                    {cropData.profiles.map((p) => (
                      <tr key={p.cluster} className="border-t border-slate-100">
                        <td className="p-2 font-semibold">{p.cluster}</td>
                        <td className="p-2">{p.cluster_name}</td>
                        <td className="p-2">{p.n_districts}</td>
                        <td className="p-2">{p.mean_yield.toFixed(1)}</td>
                        <td className="p-2">{p.detrended_yield_cv.toFixed(3)}</td>
                        <td className="p-2">{p.rain_yield_corr.toFixed(3)}</td>
                        <td className="p-2 text-xs text-slate-600">{p.top_states}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>
          </div>
        )}

        {page === "geography" && cropData && (
          <div className="space-y-6">
            <div className="flex flex-wrap items-center gap-4">
              <div className="flex items-center gap-2">
                <label className="text-sm font-medium">State:</label>
                <select
                  value={stateFilter}
                  onChange={(e) => setStateFilter(e.target.value)}
                  className="bg-white border border-slate-300 rounded px-3 py-1.5 text-sm"
                >
                  <option value="ALL">All States</option>
                  {[...new Set(cropData.districts.map((d) => d["State Name"]))].sort().map((st) => (
                    <option key={st} value={st}>{st}</option>
                  ))}
                </select>
              </div>
              <div className="flex items-center gap-2">
                <label className="text-sm font-medium">Cluster:</label>
                <select
                  value={clusterFilter}
                  onChange={(e) => setClusterFilter(e.target.value)}
                  className="bg-white border border-slate-300 rounded px-3 py-1.5 text-sm"
                >
                  <option value="ALL">All Clusters</option>
                  {cropData.profiles.map((p) => (
                    <option key={p.cluster} value={String(p.cluster)}>
                      Cluster {p.cluster}: {p.cluster_name} ({p.n_districts})
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <Card title={`District-wise Yield Stability — ${crop}`}>
              <IndiaMap
                crop={crop}
                onDistrictSelect={setMapDistrict}
              />
            </Card>

            {mapDistrict && (
              <div ref={mapDetailRef}>
                <Card title="Selected District Details">
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                  <KpiCard
                    title="District"
                    value={mapDistrict.district}
                    sub={mapDistrict.state}
                  />
                  <KpiCard
                    title="Cluster"
                    value={`Cluster ${mapDistrict.cluster}`}
                    sub={mapDistrict.cluster_name}
                  />
                  <KpiCard
                    title="Mean Yield"
                    value={`${Number(mapDistrict.mean_yield).toFixed(1)} Kg/ha`}
                  />
                  <KpiCard
                    title="Detrended CV"
                    value={Number(mapDistrict.yield_cv).toFixed(3)}
                  />
                </div>
                <div className="mt-4">
                  <button
                    onClick={() => {
                      const match = districtsList.find(
                        (d) =>
                          d["Dist Name"].toLowerCase() === String(mapDistrict.district).toLowerCase() &&
                          d["State Name"].toLowerCase() === String(mapDistrict.state).toLowerCase()
                      );
                      if (match) setSelectedDist(match);
                      setPage("districts");
                    }}
                    className="text-sm bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700 transition"
                  >
                    View Full Time-Series in District Explorer →
                  </button>
                </div>
                </Card>
              </div>
            )}

            <Card title={stateFilter === "ALL" ? `All Districts — ${crop}` : `Districts in ${stateFilter} — ${crop}`}>
              <div className="max-h-80 overflow-y-auto">
                <table className="w-full text-sm text-left">
                  <thead className="bg-slate-100 sticky top-0">
                    <tr>
                      <th className="p-2">State</th>
                      <th className="p-2">District</th>
                      <th className="p-2">Cluster</th>
                      <th className="p-2">Profile</th>
                      <th className="p-2">Mean Yield</th>
                      <th className="p-2">CV</th>
                    </tr>
                  </thead>
                  <tbody>
                    {cropData.districts
                      .filter(
                        (d) =>
                          (stateFilter === "ALL" || d["State Name"] === stateFilter) &&
                          (clusterFilter === "ALL" || String(d.cluster) === clusterFilter)
                      )
                      .map((d) => (
                        <tr
                          key={`${d["State Code"]}-${d["Dist Code"]}`}
                          onClick={() =>
                            setMapDistrict({
                              state: d["State Name"],
                              district: d["Dist Name"],
                              cluster: d.cluster,
                              cluster_name: d.cluster_name,
                              mean_yield: d.mean_yield,
                              yield_cv: d.detrended_yield_cv,
                            })
                          }
                          className="border-t border-slate-100 hover:bg-blue-50 cursor-pointer"
                        >
                          <td className="p-2">{d["State Name"]}</td>
                          <td className="p-2 font-medium text-blue-700">{d["Dist Name"]}</td>
                          <td className="p-2">{d.cluster}</td>
                          <td className="p-2 text-xs">{d.cluster_name}</td>
                          <td className="p-2">{d.mean_yield.toFixed(1)}</td>
                          <td className="p-2">{d.detrended_yield_cv.toFixed(3)}</td>
                        </tr>
                      ))}
                  </tbody>
                </table>
              </div>
            </Card>
          </div>
        )}

        {page === "climate" && climateData && (
          <div className="grid md:grid-cols-2 gap-6">
            <Card title="Rainfall (mm) vs Mean Yield (Kg/ha)">
              <ResponsiveContainer width="100%" height={280}>
                <ScatterChart>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="rain_mean" name="Rain (mm)" />
                  <YAxis dataKey="mean_yield" name="Yield" />
                  <Tooltip cursor={{ strokeDasharray: "3 3" }} />
                  <Scatter data={climateData.points} fill="#2563eb" />
                </ScatterChart>
              </ResponsiveContainer>
            </Card>

            <Card title="Temperature (°C) vs Mean Yield (Kg/ha)">
              <ResponsiveContainer width="100%" height={280}>
                <ScatterChart>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="temp_mean" name="Temp (°C)" />
                  <YAxis dataKey="mean_yield" name="Yield" />
                  <Tooltip cursor={{ strokeDasharray: "3 3" }} />
                  <Scatter data={climateData.points} fill="#ea580c" />
                </ScatterChart>
              </ResponsiveContainer>
            </Card>

            <Card title="Rainfall CV vs Detrended Yield CV">
              <ResponsiveContainer width="100%" height={280}>
                <ScatterChart>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="rain_cv" name="Rain CV" />
                  <YAxis dataKey="detrended_yield_cv" name="Yield CV" />
                  <Tooltip cursor={{ strokeDasharray: "3 3" }} />
                  <Scatter data={climateData.points} fill="#16a34a" />
                </ScatterChart>
              </ResponsiveContainer>
            </Card>

            <Card title="Drought-Year Yield Drop by Cluster">
              <ResponsiveContainer width="100%" height={280}>
                <BarChart data={climateData.cluster_means}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="cluster" />
                  <YAxis />
                  <Tooltip />
                  <Bar dataKey="drought_year_yield_drop" fill="#dc2626" name="Drought Drop Ratio" />
                </BarChart>
              </ResponsiveContainer>
            </Card>
          </div>
        )}

        {page === "districts" && distDetail && (() => {
          const tsFiltered = (distDetail.time_series || []).filter(
            (r) => r["Agricultural Year"] >= startYear && r["Agricultural Year"] <= endYear
          );
          const avgRain = tsFiltered.length
            ? tsFiltered.reduce((s, r) => s + (r.imd_total_rainfall_mm || 0), 0) / tsFiltered.length
            : 0;
          const droughtThreshold = avgRain * 0.75;

          const exportReport = () => {
            const d = distDetail.district;
            const md = [
              `# District Analytical Report: ${d["Dist Name"]} (${d["State Name"]})`,
              `- **Crop**: ${crop}`,
              `- **Period**: ${startYear}–${endYear}`,
              `- **Assigned Cluster**: Cluster ${d.cluster} (${d.cluster_name})`,
              `- **Mean Yield**: ${d.mean_yield.toFixed(1)} Kg/ha`,
              `- **Detrended CV**: ${d.detrended_yield_cv.toFixed(3)}`,
              `- **Rain-Yield Correlation**: ${d.rain_yield_corr.toFixed(3)}`,
              `- **Drought Threshold (75% of period mean)**: ${droughtThreshold.toFixed(1)} mm`,
            ].join("\n");
            const blob = new Blob([md], { type: "text/markdown;charset=utf-8;" });
            const url = URL.createObjectURL(blob);
            const a = document.createElement("a");
            a.href = url;
            a.download = `report_${crop.toLowerCase()}_${d["Dist Name"].toLowerCase().replace(/\s+/g, "_")}.md`;
            a.click();
            URL.revokeObjectURL(url);
          };

          const renderDroughtDot = (props) => {
            const { cx, cy, payload } = props;
            if (!cx || !cy || !payload) return null;
            if (payload.imd_total_rainfall_mm < droughtThreshold) {
              return <circle cx={cx} cy={cy} r={4} fill="#dc2626" stroke="#fff" strokeWidth={1.5} />;
            }
            return null;
          };

          return (
          <div className="space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-4 bg-white p-4 rounded-xl border border-slate-200/90 shadow-xs">
              <div className="flex flex-wrap items-center gap-3">
                <label className="text-sm font-medium">Select District:</label>
                <select
                  value={selectedDist ? `${selectedDist["State Code"]}-${selectedDist["Dist Code"]}` : ""}
                  onChange={(e) => {
                    const [sc, dc] = e.target.value.split("-").map(Number);
                    setSelectedDist(districtsList.find((d) => d["State Code"] === sc && d["Dist Code"] === dc));
                  }}
                  className="bg-white border border-slate-300 rounded-lg px-3 py-1.5 text-sm"
                >
                  {districtsList.map((d) => (
                    <option key={`${d["State Code"]}-${d["Dist Code"]}`} value={`${d["State Code"]}-${d["Dist Code"]}`}>
                      {d["State Name"]} — {d["Dist Name"]}
                    </option>
                  ))}
                </select>
              </div>

              <div className="flex flex-wrap items-center gap-4">
                <div className="flex items-center gap-2 text-xs text-slate-600">
                  <span className="font-medium">Years:</span>
                  <input
                    type="number"
                    min={1990}
                    max={endYear}
                    value={startYear}
                    onChange={(e) => setStartYear(Math.max(1990, Math.min(endYear, Number(e.target.value))))}
                    className="w-16 border border-slate-300 rounded px-2 py-1 text-xs tabular-nums"
                  />
                  <span>to</span>
                  <input
                    type="number"
                    min={startYear}
                    max={2015}
                    value={endYear}
                    onChange={(e) => setEndYear(Math.min(2015, Math.max(startYear, Number(e.target.value))))}
                    className="w-16 border border-slate-300 rounded px-2 py-1 text-xs tabular-nums"
                  />
                </div>
                <button
                  onClick={exportReport}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold rounded-lg bg-slate-900 text-white hover:bg-slate-800 transition"
                >
                  <FileDown className="w-3.5 h-3.5" />
                  Export Report
                </button>
              </div>
            </div>

            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <KpiCard title="Assigned Cluster" value={`Cluster ${distDetail.district.cluster}`} sub={distDetail.district.cluster_name} />
              <KpiCard title="Mean Yield" value={`${distDetail.district.mean_yield.toFixed(1)} Kg/ha`} />
              <KpiCard title="Detrended CV" value={distDetail.district.detrended_yield_cv.toFixed(3)} />
              <KpiCard title="Rain-Yield Corr" value={distDetail.district.rain_yield_corr.toFixed(3)} />
            </div>

            <div className="grid md:grid-cols-2 gap-6">
              <Card title={`Historical Yield Trend (${startYear}–${endYear}) • Red = Drought Year`}>
                <ResponsiveContainer width="100%" height={260}>
                  <LineChart data={tsFiltered}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="Agricultural Year" />
                    <YAxis />
                    <Tooltip />
                    <Line type="monotone" dataKey="Yield (Kg per ha)" stroke="#2563eb" strokeWidth={2} dot={renderDroughtDot} />
                  </LineChart>
                </ResponsiveContainer>
              </Card>
              <Card title={`Seasonal Rainfall Trend (mm) • Red = <75% Mean`}>
                <ResponsiveContainer width="100%" height={260}>
                  <LineChart data={tsFiltered}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="Agricultural Year" />
                    <YAxis />
                    <Tooltip />
                    <Line type="monotone" dataKey="imd_total_rainfall_mm" stroke="#0891b2" strokeWidth={2} dot={renderDroughtDot} />
                  </LineChart>
                </ResponsiveContainer>
              </Card>
            </div>
          </div>
          );
        })()}
        {page === "compare" && (
          <CompareView
            overview={overview}
            crop={crop}
            districts={cropData?.districts || []}
          />
        )}

        {page === "explorer" && (
          <DataExplorer
            crop={crop}
            districts={cropData?.districts || []}
          />
        )}
      </main>
    </div>
  );
}

function KpiCard({ title, value, sub }) {
  return (
    <div className="bg-white rounded-xl border border-slate-200/90 p-4 shadow-xs hover:shadow-sm transition-shadow">
      <div className="text-[11px] font-semibold text-slate-500 uppercase tracking-wider">{title}</div>
      <div className="text-2xl font-bold text-slate-900 mt-1.5 tabular-nums">{value}</div>
      {sub && <div className="text-xs text-slate-500 mt-1">{sub}</div>}
    </div>
  );
}

function Card({ title, children }) {
  return (
    <div className="bg-white rounded-xl border border-slate-200/90 p-5 shadow-xs">
      <h2 className="text-sm font-bold text-slate-800 tracking-tight mb-3.5">{title}</h2>
      {children}
    </div>
  );
}
