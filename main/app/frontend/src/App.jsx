import { useEffect, useState } from "react";
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid,
  LineChart, Line, ScatterChart, Scatter, Legend, Cell
} from "recharts";
import { LayoutDashboard, Map, Sprout, CloudRain, Search } from "lucide-react";
import IndiaMap from "./IndiaMap";

const COLORS = ["#2563eb", "#16a34a", "#ea580c", "#9333ea", "#dc2626", "#0891b2"];
const CROPS = ["RICE", "CHICKPEA", "GROUNDNUT", "PEARL MILLET", "SUGARCANE"];

const NAV = [
  { id: "overview", label: "Overview", icon: LayoutDashboard },
  { id: "geography", label: "Geography", icon: Map },
  { id: "crops", label: "Crops", icon: Sprout },
  { id: "climate", label: "Climate", icon: CloudRain },
  { id: "districts", label: "Districts", icon: Search },
];

export default function App() {
  const [page, setPage] = useState("overview");
  const [mapDistrict, setMapDistrict] = useState(null);
  const [crop, setCrop] = useState("RICE");
  const [overview, setOverview] = useState(null);
  const [cropData, setCropData] = useState(null);
  const [climateData, setClimateData] = useState(null);
  const [districtsList, setDistrictsList] = useState([]);
  const [selectedDist, setSelectedDist] = useState(null);
  const [distDetail, setDistDetail] = useState(null);
  const [clusterFilter, setClusterFilter] = useState("ALL");
  const [stateFilter, setStateFilter] = useState("ALL");

  useEffect(() => {
    fetch("/api/overview").then((r) => r.json()).then(setOverview);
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
      <header className="bg-slate-900 text-white px-6 py-4 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold tracking-tight">BDA-023: Yield Stability Segmentation</h1>
          <p className="text-xs text-slate-300">ICRISAT + IMD + NASA POWER (1990–2015) • Spark MLlib K-Means</p>
        </div>
        <div className="flex items-center gap-2">
          <span className="text-xs text-slate-300">Active Crop:</span>
          <select
            value={crop}
            onChange={(e) => setCrop(e.target.value)}
            className="bg-slate-800 text-white text-sm rounded px-3 py-1.5 border border-slate-700"
          >
            {CROPS.map((c) => <option key={c} value={c}>{c}</option>)}
          </select>
        </div>
      </header>

      <nav className="bg-white border-b border-slate-200 px-6 flex gap-2 overflow-x-auto">
        {NAV.map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            onClick={() => setPage(id)}
            className={`flex items-center gap-2 px-4 py-3 text-sm font-medium border-b-2 transition ${page === id ? "border-blue-600 text-blue-600" : "border-transparent text-slate-600 hover:text-slate-900"
              }`}
          >
            <Icon className="w-4 h-4" />
            {label}
          </button>
        ))}
      </nav>

      <main className="flex-1 p-6 max-w-7xl w-full mx-auto space-y-6">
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

        {page === "districts" && distDetail && (
          <div className="space-y-6">
            <div className="flex flex-wrap items-center gap-4">
              <label className="text-sm font-medium">Select District:</label>
              <select
                value={selectedDist ? `${selectedDist["State Code"]}-${selectedDist["Dist Code"]}` : ""}
                onChange={(e) => {
                  const [sc, dc] = e.target.value.split("-").map(Number);
                  setSelectedDist(districtsList.find((d) => d["State Code"] === sc && d["Dist Code"] === dc));
                }}
                className="bg-white border border-slate-300 rounded px-3 py-1.5 text-sm"
              >
                {districtsList.map((d) => (
                  <option key={`${d["State Code"]}-${d["Dist Code"]}`} value={`${d["State Code"]}-${d["Dist Code"]}`}>
                    {d["State Name"]} — {d["Dist Name"]}
                  </option>
                ))}
              </select>
            </div>

            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <KpiCard title="Assigned Cluster" value={`Cluster ${distDetail.district.cluster}`} sub={distDetail.district.cluster_name} />
              <KpiCard title="Mean Yield" value={`${distDetail.district.mean_yield.toFixed(1)} Kg/ha`} />
              <KpiCard title="Detrended CV" value={distDetail.district.detrended_yield_cv.toFixed(3)} />
              <KpiCard title="Rain-Yield Corr" value={distDetail.district.rain_yield_corr.toFixed(3)} />
            </div>

            <div className="grid md:grid-cols-2 gap-6">
              <Card title="Historical Yield Trend (1990–2015)">
                <ResponsiveContainer width="100%" height={260}>
                  <LineChart data={distDetail.time_series}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="Agricultural Year" />
                    <YAxis />
                    <Tooltip />
                    <Line type="monotone" dataKey="Yield (Kg per ha)" stroke="#2563eb" strokeWidth={2} dot={false} />
                  </LineChart>
                </ResponsiveContainer>
              </Card>
              <Card title="Seasonal Rainfall Trend (mm)">
                <ResponsiveContainer width="100%" height={260}>
                  <LineChart data={distDetail.time_series}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="Agricultural Year" />
                    <YAxis />
                    <Tooltip />
                    <Line type="monotone" dataKey="imd_total_rainfall_mm" stroke="#0891b2" strokeWidth={2} dot={false} />
                  </LineChart>
                </ResponsiveContainer>
              </Card>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}

function KpiCard({ title, value, sub }) {
  return (
    <div className="bg-white rounded-lg border border-slate-200 p-4 shadow-sm">
      <div className="text-xs font-medium text-slate-500 uppercase">{title}</div>
      <div className="text-2xl font-bold mt-1">{value}</div>
      {sub && <div className="text-xs text-slate-500 mt-1">{sub}</div>}
    </div>
  );
}

function Card({ title, children }) {
  return (
    <div className="bg-white rounded-lg border border-slate-200 p-4 shadow-sm">
      <h2 className="text-sm font-semibold text-slate-800 mb-3">{title}</h2>
      {children}
    </div>
  );
}
