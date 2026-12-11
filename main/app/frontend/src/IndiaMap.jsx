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

    const style = (feature) => {
        const data = feature.properties.selected_crop;

        return {
            fillColor: data
                ? COLORS[data.cluster % COLORS.length]
                : "#cbd5e1",
            weight: 0.7,
            opacity: 1,
            color: "#475569",
            fillOpacity: data ? 0.75 : 0.25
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
            <div className="flex flex-wrap gap-4 text-xs">
                {COLORS.map((color, i) => (
                    <div key={i} className="flex items-center gap-2">
                        <span
                            className="w-3 h-3 rounded-sm"
                            style={{ backgroundColor: color }}
                        />
                        Cluster {i}
                    </div>
                ))}

                <div className="flex items-center gap-2">
                    <span className="w-3 h-3 rounded-sm bg-slate-300" />
                    No data
                </div>
            </div>

            <MapContainer
                center={[22.5, 82.5]}
                zoom={4}
                minZoom={3}
                maxZoom={9}
                scrollWheelZoom
                style={{
                    height: "650px",
                    width: "100%",
                    borderRadius: "12px",
                    background: "#f8fafc"
                }}
            >
                <MapUpdater geojson={geojson} />

                <GeoJSON
                    key={crop}
                    data={geojson}
                    style={style}
                    onEachFeature={onEachFeature}
                />
            </MapContainer>
        </div>
    );
}