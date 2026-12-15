
import { useCallback, useEffect, useMemo, useState } from "react";
import { supabase } from "./supabaseClient";
import "./App.css";

const INCIDENT_TYPES = [
  "POSSIBLE_COLLISION",
  "HARSH_BRAKING",
  "SUDDEN_STEERING",
];

function isIncident(status) {
  const value = String(status || "").trim().toUpperCase();
  return value !== "" && value !== "NORMAL" && value !== "NO INCIDENT";
}

function getIncidentType(status) {
  const value = String(status || "").trim().toUpperCase();
  return INCIDENT_TYPES.find((type) => value.includes(type)) || value || "INCIDENT";
}

function buildVehicleSummaries(records) {
  const grouped = {};

  records.forEach((record) => {
    const id = String(record.Vehicle || "").trim();
    if (!id) return;
    if (!grouped[id]) grouped[id] = [];
    grouped[id].push(record);
  });

  return Object.entries(grouped)
    .map(([id, readings]) => {
      const sorted = [...readings].sort((a, b) =>
        String(b.Time || "").localeCompare(String(a.Time || ""))
      );

      const latest = sorted[0];
      const incidentReadings = readings.filter((r) => isIncident(r.Status));
      const incidentTypes = [
        ...new Set(incidentReadings.map((r) => getIncidentType(r.Status))),
      ];

      return {
        id,
        latest,
        readings,
        incidentCount: incidentReadings.length,
        incidentTypes,
        status: incidentTypes.length ? incidentTypes.join(", ") : "NO INCIDENT",
      };
    })
    .sort((a, b) => a.id.localeCompare(b.id));
}

function formatNumber(value, digits = 1) {
  const number = Number(value);
  return Number.isFinite(number) ? number.toFixed(digits) : "—";
}

function App() {
  const [records, setRecords] = useState([]);
  const [selectedVehicle, setSelectedVehicle] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [lastUpdated, setLastUpdated] = useState(null);

  const fetchVehicles = useCallback(async () => {
    setLoading(true);
    let allRecords = [];
    let from = 0;
    const pageSize = 1000;

    try {
      while (true) {
        const { data, error: fetchError } = await supabase
          .from("vehicle_telemetry")
          .select("*")
          .order("Time", { ascending: false })
          .range(from, from + pageSize - 1);

        if (fetchError) throw fetchError;

        allRecords = [...allRecords, ...(data || [])];

        if (!data || data.length < pageSize) break;
        from += pageSize;
      }

      setRecords(allRecords);
      setError("");
      setLastUpdated(new Date());
    } catch (err) {
      setError(err.message || "Unable to load telemetry data.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchVehicles();

    const channel = supabase
      .channel("vehicle-telemetry-live")
      .on(
        "postgres_changes",
        {
          event: "*",
          schema: "public",
          table: "vehicle_telemetry",
        },
        () => fetchVehicles()
      )
      .subscribe();

    return () => {
      supabase.removeChannel(channel);
    };
  }, [fetchVehicles]);

  const vehicles = useMemo(
    () => buildVehicleSummaries(records),
    [records]
  );

  useEffect(() => {
    if (!vehicles.length) {
      setSelectedVehicle("");
      return;
    }

    if (!vehicles.some((vehicle) => vehicle.id === selectedVehicle)) {
      setSelectedVehicle(vehicles[0].id);
    }
  }, [vehicles, selectedVehicle]);

  const selected = vehicles.find((v) => v.id === selectedVehicle);
  const selectedReadings = selected
    ? [...selected.readings]
        .sort((a, b) =>
          String(a.Time || "").localeCompare(String(b.Time || ""))
        )
        .slice(-24)
    : [];

  const incidents = records.filter((r) => isIncident(r.Status));
  const incidentVehicles = vehicles.filter((v) => v.incidentCount > 0);
  const normalVehicles = vehicles.length - incidentVehicles.length;

  const incidentCounts = INCIDENT_TYPES.map((type) => ({
    type,
    count: incidents.filter((r) =>
      String(r.Status || "").toUpperCase().includes(type)
    ).length,
  }));

  const maxIncidentCount = Math.max(
    1,
    ...incidentCounts.map((item) => item.count)
  );

  const latestIncident = [...incidents].sort((a, b) =>
    String(b.Time || "").localeCompare(String(a.Time || ""))
  );

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">D</div>
          <div>
            <h1>DriveTrace<span> AI</span></h1>
            <p>VEHICLE INTELLIGENCE</p>
          </div>
        </div>

        <div className="side-label">WORKSPACE</div>
        <nav className="side-nav">
          <a className="nav-link active" href="#overview">
            <span>▦</span> Command Center
          </a>
          <a className="nav-link" href="#fleet">
            <span>▤</span> Fleet Monitor
          </a>
          <a className="nav-link" href="#analytics">
            <span>⌁</span> Telemetry Analytics
          </a>
          <a className="nav-link" href="#incidents">
            <span>⚠</span> Incident Reports
          </a>
        </nav>

        <div className="sidebar-bottom">
          <div className="system-indicator">
            <span className="live-dot" />
            <div>
              <strong>System online</strong>
              <small>Telemetry interface</small>
            </div>
          </div>
          <div className="sidebar-tagline">
            BEYOND THE CRASH
            <span>Every Event Matters.</span>
          </div>
        </div>
      </aside>

      <main className="main-content" id="overview">
        <header className="topbar">
          <div>
            <div className="eyebrow">VEHICLE DATA / OVERVIEW</div>
            <h2>Command Center</h2>
          </div>
          <div className="topbar-actions">
            <div className="connection-pill">
              <span className="live-dot" />
              LIVE DATABASE
            </div>
            <button className="refresh-button" onClick={fetchVehicles}>
              ↻ <span>Refresh</span>
            </button>
          </div>
        </header>

        {error && <div className="error-banner">Database error: {error}</div>}

        <section className="hero-panel">
          <div className="hero-copy">
            <div className="hero-kicker">
              <span className="live-dot" /> INTELLIGENT VEHICLE MONITORING
            </div>
            <h2>Every journey.<br /><span>Every event.</span></h2>
            <p>
              Monitor vehicle telemetry, detect critical driving events
              and understand what happens before and beyond an incident.
            </p>
          </div>
          <div className="hero-visual" aria-hidden="true">
            <div className="radar-ring ring-one" />
            <div className="radar-ring ring-two" />
            <div className="radar-ring ring-three" />
            <div className="radar-center">DT<span>AI</span></div>
            <div className="radar-sweep" />
            <div className="radar-caption">FLEET SIGNAL</div>
          </div>
          <div className="hero-footer">
            <span>DRIVETRACE AI</span>
            <span>REAL-TIME TELEMETRY INTELLIGENCE</span>
          </div>
        </section>

        <section className="stats-grid">
          <StatCard label="TOTAL VEHICLES" value={vehicles.length} icon="▤" detail="Vehicles detected" />
          <StatCard label="NORMAL VEHICLES" value={normalVehicles} icon="✓" detail="No historical incidents" />
          <StatCard label="INCIDENT VEHICLES" value={incidentVehicles.length} icon="⚠" detail="With incident history" alert />
          <StatCard label="TELEMETRY RECORDS" value={records.length.toLocaleString()} icon="⌁" detail="Stored data readings" />
        </section>

        <section className="section-block" id="fleet">
          <div className="section-heading">
            <div>
              <div className="eyebrow">LIVE MONITORING</div>
              <h3>Fleet Overview</h3>
            </div>
            <span className="section-meta">{vehicles.length} VEHICLES CONNECTED</span>
          </div>

          {loading && !records.length ? (
            <div className="empty-panel">Loading vehicle telemetry...</div>
          ) : vehicles.length === 0 ? (
            <div className="empty-panel">No vehicle telemetry records found.</div>
          ) : (
            <div className="fleet-grid">
              {vehicles.map((vehicle) => (
                <button
                  className={`vehicle-card ${selectedVehicle === vehicle.id ? "selected" : ""}`}
                  key={vehicle.id}
                  onClick={() => setSelectedVehicle(vehicle.id)}
                >
                  <div className="vehicle-card-top">
                    <span className="vehicle-icon">▰</span>
                    <span className="vehicle-select-indicator" />
                  </div>
                  <strong>{vehicle.id}</strong>
                  <div className="vehicle-speed">
                    {formatNumber(vehicle.latest.Speed, 0)}
                    <small> km/h</small>
                  </div>
                  <div className="vehicle-card-bottom">
                    <span>LIVE SPEED</span>
                    <span>{vehicle.readings.length.toLocaleString()} READINGS</span>
                  </div>
                </button>
              ))}
            </div>
          )}
        </section>

        <section className="detail-grid" id="analytics">
          <div className="panel vehicle-detail-panel">
            <div className="panel-heading">
              <div>
                <div className="eyebrow">SELECTED VEHICLE</div>
                <h3>{selected ? selected.id : "Vehicle details"}</h3>
              </div>
              {selected && (
                <span className={`status-chip ${selected.incidentCount ? "danger" : "safe"}`}>
                  {selected.incidentCount ? "INCIDENT HISTORY" : "NO INCIDENT"}
                </span>
              )}
            </div>

            {selected ? (
              <>
                <div className="sensor-grid">
                  <Sensor label="SPEED" value={formatNumber(selected.latest.Speed, 1)} unit="km/h" icon="↗" />
                  <Sensor label="ACCELERATION" value={formatNumber(selected.latest.Acceleration, 2)} unit="m/s²" icon="⌁" />
                  <Sensor label="STEERING" value={formatNumber(selected.latest.Steering, 1)} unit="deg" icon="↔" />
                  <Sensor label="BRAKE" value={String(selected.latest.Brake || "—").toUpperCase()} unit="" icon="◉" />
                </div>
                <div className="detail-footer">
                  <div>
                    <span>INCIDENT READINGS</span>
                    <strong>{selected.incidentCount}</strong>
                  </div>
                  <div>
                    <span>LAST RECORDED TIME</span>
                    <strong>{selected.latest.Time || "—"}</strong>
                  </div>
                </div>
                {selected.incidentTypes.length > 0 && (
                  <div className="incident-tags">
                    {selected.incidentTypes.map((type) => (
                      <span key={type}>{type.replaceAll("_", " ")}</span>
                    ))}
                  </div>
                )}
              </>
            ) : (
              <div className="empty-panel">Select a vehicle to view its sensor data.</div>
            )}
          </div>

          <div className="panel chart-panel">
            <div className="panel-heading">
              <div>
                <div className="eyebrow">TELEMETRY STREAM</div>
                <h3>Speed Analytics</h3>
              </div>
              <span className="chart-unit">KM/H</span>
            </div>
            {selectedReadings.length ? (
              <>
                <div className="speed-chart">
                  {selectedReadings.map((reading, index) => {
                    const speed = Math.max(0, Number(reading.Speed) || 0);
                    const maxSpeed = Math.max(
                      100,
                      ...selectedReadings.map((r) => Number(r.Speed) || 0)
                    );
                    const height = Math.max(4, (speed / maxSpeed) * 100);
                    return (
                      <div className="speed-bar-wrap" key={`${reading.Time}-${index}`}>
                        <div
                          className="speed-bar"
                          style={{ height: `${height}%` }}
                          title={`${speed} km/h at ${reading.Time}`}
                        />
                      </div>
                    );
                  })}
                </div>
                <div className="chart-axis">
                  <span>EARLIER READINGS</span>
                  <span>LATEST READINGS</span>
                </div>
              </>
            ) : (
              <div className="empty-panel">No speed data available.</div>
            )}
          </div>
        </section>

        <section className="bottom-grid" id="incidents">
          <div className="panel incident-breakdown">
            <div className="panel-heading">
              <div>
                <div className="eyebrow">AI EVENT DETECTION</div>
                <h3>Incident Breakdown</h3>
              </div>
              <span className="section-meta">ALL RECORDS</span>
            </div>
            <div className="incident-bars">
              {incidentCounts.map((item) => (
                <div className="incident-bar-row" key={item.type}>
                  <div className="incident-bar-label">
                    <span>{item.type.replaceAll("_", " ")}</span>
                    <strong>{item.count}</strong>
                  </div>
                  <div className="incident-track">
                    <div
                      className="incident-fill"
                      style={{ width: `${(item.count / maxIncidentCount) * 100}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
            <div className="breakdown-footer">
              <span>TOTAL INCIDENT READINGS</span>
              <strong>{incidents.length.toLocaleString()}</strong>
            </div>
          </div>

          <div className="panel ai-panel">
            <div className="ai-symbol">✳</div>
            <div className="eyebrow">AI VEHICLE INTELLIGENCE</div>
            <h3>Analysis insight</h3>
            {selected ? (
              <>
                <p>
                  {selected.latest.AI_Analysis ||
                    (selected.incidentCount
                      ? `Incident history detected for ${selected.id}. ${selected.incidentTypes.map((t) => t.replaceAll("_", " ").toLowerCase()).join(", ")} recorded in the telemetry data.`
                      : `No incident has been recorded for ${selected.id} in the available telemetry history.`)}
                </p>
                <div className="ai-vehicle-label">ANALYSING {selected.id}</div>
              </>
            ) : (
              <p>Select a vehicle to view its available AI analysis.</p>
            )}
          </div>
        </section>

        <section className="panel history-panel">
          <div className="panel-heading">
            <div>
              <div className="eyebrow">EVENT LOG</div>
              <h3>Incident History</h3>
            </div>
            <span className="incident-total">{incidents.length} INCIDENT READINGS</span>
          </div>
          {latestIncident.length ? (
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>VEHICLE</th>
                    <th>INCIDENT TYPE</th>
                    <th>SPEED</th>
                    <th>ACCELERATION</th>
                    <th>TIME</th>
                    <th>EVENT</th>
                  </tr>
                </thead>
                <tbody>
                  {latestIncident.slice(0, 12).map((item, index) => (
                    <tr key={`${item.Vehicle}-${item.Time}-${index}`}>
                      <td className="table-vehicle">{String(item.Vehicle || "").trim()}</td>
                      <td>{getIncidentType(item.Status).replaceAll("_", " ")}</td>
                      <td>{formatNumber(item.Speed, 1)} km/h</td>
                      <td>{formatNumber(item.Acceleration, 2)} m/s²</td>
                      <td>{item.Time || "—"}</td>
                      <td><span className="event-badge">INCIDENT DETECTED</span></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="empty-panel">No incidents found in the available records.</div>
          )}
        </section>

        <footer className="footer">
          <span>DRIVETRACE AI <b>•</b> BEYOND THE CRASH — EVERY EVENT MATTERS</span>
          <span>
            {lastUpdated
              ? `LAST SYNC: ${lastUpdated.toLocaleTimeString()}`
              : "WAITING FOR DATABASE"}
          </span>
        </footer>
      </main>
    </div>
  );
}

function StatCard({ label, value, icon, detail, alert }) {
  return (
    <div className={`stat-card ${alert ? "stat-alert" : ""}`}>
      <div className="stat-top">
        <span>{label}</span>
        <span className="stat-icon">{icon}</span>
      </div>
      <strong className="stat-value">{value}</strong>
      <span className="stat-detail">{detail}</span>
    </div>
  );
}

function Sensor({ label, value, unit, icon }) {
  return (
    <div className="sensor-card">
      <div className="sensor-top">
        <span>{label}</span>
        <span>{icon}</span>
      </div>
      <div className="sensor-value">
        {value}<small>{unit ? ` ${unit}` : ""}</small>
      </div>
    </div>
  );
}

export default App;
