import { useEffect, useState } from "react";
import {
    MapContainer,
    GeoJSON,
    useMap
} from "react-leaflet";

const COLORS = [
    "#2563eb",
    "#16a34a",
    "#ea580c",
    "#9333ea",
    "#dc2626",
    "#0891b2"
];

function MapUpdater({ geojson }) {
    const map = useMap();

    useEffect(() => {
        map.invalidateSize();
    }, [geojson, map]);

    return null;
}

export default function IndiaMap({ crop, onDistrictSelect }) {
    const [geojson, setGeojson] = useState(null);
    const [loading, setLoading] = useState(true);
    const [layerMode, setLayerMode] = useState("cluster");

    useEffect(() => {
        setLoading(true);

        fetch(`/api/geography/${encodeURIComponent(crop)}`)
            .then((r) => {
                if (!r.ok) throw new Error("Failed to load map");
                return r.json();
            })
            .then(setGeojson)
            .catch(console.error)
            .finally(() => setLoading(false));
    }, [crop]);

    if (loading) {
        return <div className="p-10 text-center">Loading India map...</div>;
    }

    if (!geojson) {
        return <div className="p-10 text-center">Unable to load map.</div>;
    }

    const getYieldColor = (val) => {
        if (val == null) return "#cbd5e1";
        if (val > 2500) return "#15803d";
        if (val > 1500) return "#22c55e";
        if (val > 800) return "#eab308";
        return "#f97316";
    };

    const getCvColor = (val) => {
        if (val == null) return "#cbd5e1";
        if (val < 0.15) return "#2563eb";
        if (val < 0.25) return "#0891b2";
        if (val < 0.35) return "#f59e0b";
        return "#dc2626";
    };

    const style = (feature) => {
        const data = feature.properties.selected_crop;
        let fillColor = "#cbd5e1";
        if (data) {
            if (layerMode === "cluster") fillColor = COLORS[data.cluster % COLORS.length];
            else if (layerMode === "yield") fillColor = getYieldColor(data.mean_yield);
            else if (layerMode === "cv") fillColor = getCvColor(data.yield_cv);
        }

        return {
            fillColor,
            weight: 0.7,
            opacity: 1,
            color: "#475569",
            fillOpacity: data ? 0.78 : 0.25
        };
    };

    const onEachFeature = (feature, layer) => {
        const p = feature.properties;
        const data = p.selected_crop;

        layer.bindTooltip(
            `${p.district}, ${p.state_name}${data ? ` — Cluster ${data.cluster}` : " — No data"
            }`
        );

        layer.on({
            click: () => {
                if (data) {
                    onDistrictSelect({
                        state: p.state_name,
                        district: p.district,
                        cluster: data.cluster,
                        cluster_name: data.cluster_name,
                        mean_yield: data.mean_yield,
                        yield_cv: data.yield_cv
                    });
                }
            }
        });
    };

    return (
        <div className="space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex flex-wrap gap-4 text-xs">
                    {layerMode === "cluster" && COLORS.map((color, i) => (
                        <div key={i} className="flex items-center gap-2">
                            <span
                                className="w-3 h-3 rounded-sm"
                                style={{ backgroundColor: color }}
                            />
                            Cluster {i}
                        </div>
                    ))}
                    {layerMode === "yield" && (
                        <>
                            <span className="flex items-center gap-1.5"><span className="w-3 h-3 rounded-sm bg-[#15803d]" /> &gt;2500 kg/ha</span>
                            <span className="flex items-center gap-1.5"><span className="w-3 h-3 rounded-sm bg-[#22c55e]" /> 1500–2500</span>
                            <span className="flex items-center gap-1.5"><span className="w-3 h-3 rounded-sm bg-[#eab308]" /> 800–1500</span>
                            <span className="flex items-center gap-1.5"><span className="w-3 h-3 rounded-sm bg-[#f97316]" /> &lt;800</span>
                        </>
                    )}
                    {layerMode === "cv" && (
                        <>
                            <span className="flex items-center gap-1.5"><span className="w-3 h-3 rounded-sm bg-[#2563eb]" /> Stable (&lt;0.15)</span>
                            <span className="flex items-center gap-1.5"><span className="w-3 h-3 rounded-sm bg-[#0891b2]" /> Moderate (0.15–0.25)</span>
                            <span className="flex items-center gap-1.5"><span className="w-3 h-3 rounded-sm bg-[#f59e0b]" /> Variable (0.25–0.35)</span>
                            <span className="flex items-center gap-1.5"><span className="w-3 h-3 rounded-sm bg-[#dc2626]" /> Volatile (&gt;0.35)</span>
                        </>
                    )}

                    <div className="flex items-center gap-2">
                        <span className="w-3 h-3 rounded-sm bg-slate-300" />
                        No data
                    </div>
                </div>

                <div className="flex items-center gap-1 bg-slate-100 p-1 rounded-lg text-xs font-medium">
                    {[
                        ["cluster", "Cluster"],
                        ["yield", "Mean Yield"],
                        ["cv", "Detrended CV"],
                    ].map(([id, label]) => (
                        <button
                            key={id}
                            onClick={() => setLayerMode(id)}
                            className={`px-2.5 py-1 rounded-md transition ${layerMode === id ? "bg-white text-slate-900 shadow-xs" : "text-slate-600 hover:text-slate-900"}`}
                        >
                            {label}
                        </button>
                    ))}
                </div>
            </div>

            <MapContainer
                center={[22.5, 82.5]}
                zoom={5}
                minZoom={5}
                maxZoom={9}
                scrollWheelZoom={false}
                style={{
                    height: "750px",
                    width: "100%",
                    borderRadius: "12px",
                    background: "#f8fafc"
                }}
            >
                <MapUpdater geojson={geojson} />

                <GeoJSON
                    key={`${crop}-${layerMode}`}
                    data={geojson}
                    style={style}
                    onEachFeature={onEachFeature}
                />
            </MapContainer>
        </div>
    );
}