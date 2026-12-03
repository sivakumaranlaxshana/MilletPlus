import { useEffect, useState } from "react";
import { EquipmentSummary, FarmResourceRating, FarmerStars } from "./FarmEquipment.jsx";
import { areaText } from "./landArea.js";
import { apiRequest } from "../api";
import { tamilText } from "../translations";
import "../pages/FarmerDashboard.css";

const number = (value) => value == null ? "—" : String(value);

export function NotificationInbox({ lang = "en" }) {
  const t = (s) => lang === "ta" ? tamilText(s) : s;
  const [data, setData] = useState({ rows: [], unread_count: 0 });
  const [offset, setOffset] = useState(0);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [revision, setRevision] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    let sequence = 0;
    async function load() {
      const current = ++sequence;
      try {
        const result = await apiRequest(`/notifications?offset=${offset}&limit=10`, { signal: controller.signal });
        if (!controller.signal.aborted && current === sequence) { setData(result); setError(""); }
      } catch (err) { if (!controller.signal.aborted && current === sequence) setError(err.message); }
    }
    load();
    const timer = setInterval(load, 30000);
    return () => { controller.abort(); clearInterval(timer); };
  }, [offset, revision]);
  async function mark(id) {
    if (busy) return;
    setBusy(true);
    try { await apiRequest(`/notifications/${id}/read`, { method: "PATCH" }); setRevision(v => v + 1); }
    catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }
  return <details className="fo-panel fo-inbox">
    <summary>{t("Notifications")} · {data.unread_count} {t("Unread")}</summary>
    <button type="button" onClick={() => setRevision(v => v + 1)}>{t("Refresh")}</button>
    {error && <p role="alert">{error}</p>}
    {!data.rows.length && <p>{t("No notifications yet.")}</p>}
    {data.rows.map(row => <article key={row.id} className="fo-notification">
      <strong>{row.order_id ? `${t("Booking")} #${row.order_id}` : `${t("Harvest")} #${row.harvest_id}`}</strong><p>{row.message}</p>
      <small>{row.created_at}</small>{" "}
      {!row.read_at && <button type="button" disabled={busy} onClick={() => mark(row.id)}>{t("Mark as read")}</button>}
    </article>)}
    <div className="fo-actions">
      <button type="button" disabled={!offset} onClick={() => setOffset(v => Math.max(0, v - 10))}>{t("Previous")}</button>
      <button type="button" disabled={data.rows.length < 10} onClick={() => setOffset(v => v + 10)}>{t("Next")}</button>
    </div>
  </details>;
}

function Metrics({ row, t, lang = "en" }) {
  return <><FarmResourceRating row={row} lang={lang} /><dl className="fo-metrics">{[
    ["Total area (acres)", row.total_area_acres], ["Planted area (acres)", row.planted_area_acres],
    ["Active crops", row.active_crops], ["Expected harvest (kg)", row.expected_quantity_kg],
    ["Next expected harvest", row.next_harvest_date], ["Recorded harvest (kg)", row.actual_harvest_kg],
    ["Stock on hand (kg)", row.stock_on_hand_kg], ["Reserved (kg)", row.reserved_kg],
    ["Available (kg)", row.available_kg],
  ].map(([label, value]) => <div key={label}><dt>{t(label)}</dt><dd>{number(value)}</dd></div>)}</dl></>;
}

function displayAmount(value, lang) {
  if (value == null || value === "" || !Number.isFinite(Number(value))) return "—";
  return Number(value).toLocaleString(lang === "ta" ? "ta-LK" : "en-GB", { maximumFractionDigits: 2 });
}

function harvestDay(value, lang) {
  if (!value) return null;
  const date = new Date(`${String(value).slice(0, 10)}T00:00:00+05:30`);
  if (Number.isNaN(date.getTime())) return null;
  return new Intl.DateTimeFormat(lang === "ta" ? "ta-LK" : "en-GB", {
    day: "numeric", month: "short", year: "numeric", timeZone: "Asia/Colombo",
  }).format(date);
}

function OverviewIcon({ name }) {
  const paths = {
    area: <><path d="m3 8 9-5 9 5-9 5-9-5Z" /><path d="m3 12 9 5 9-5M3 16l9 5 9-5" /></>,
    crop: <><path d="M12 21v-9M12 15C5 15 3 10 3 5c7 0 9 4 9 10ZM12 12c0-6 4-9 9-9 0 6-3 9-9 9Z" /></>,
    harvest: <><rect x="4" y="5" width="16" height="16" rx="3" /><path d="M8 3v4M16 3v4M4 10h16m-12 6 3 3 5-6" /></>,
    tasks: <><rect x="5" y="4" width="14" height="17" rx="2" /><path d="M9 3h6v4H9zM9 12h6M9 16h4" /></>,
  };
  return <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{paths[name]}</svg>;
}

export function FarmerMetrics({ lang = "en", revision = 0, taskCount = null,
  onManageFarms, onAddCrop, onOpenCrops, onOpenReminders, busy = false }) {
  const t = s => lang === "ta" ? tamilText(s) : s;
  const [result, setResult] = useState(null);
  const [retry, setRetry] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    apiRequest("/farmer/operations", { signal: controller.signal }).then(row => {
      if (!controller.signal.aborted) setResult({ row, revision, retry });
    }).catch(error => {
      if (!controller.signal.aborted) setResult({ error: error.message, revision, retry });
    });
    return () => controller.abort();
  }, [revision, retry]);
  const current = result?.revision === revision && result?.retry === retry ? result : null;
  const row = current?.row;
  const date = harvestDay(row?.next_harvest_date, lang);
  return <section className="fo-overview" aria-label={t("Farm overview")}>
    <div className="fo-overview-heading">
      <div><span className="fo-kicker">{t("MY FARM WORKSPACE")}</span>
        <h2>{t("Farm overview")}</h2><p>{t("Your saved farm records, at a glance.")}</p></div>
      <div className="fo-overview-actions">
        <button type="button" className="fd-button fd-outline" disabled={busy} onClick={onManageFarms}>{t("Manage farms")}</button>
        <button type="button" className="fd-button fd-red" disabled={busy} onClick={onAddCrop}>+ {t("Add Crop")}</button>
      </div>
    </div>
    {!current && <p className="fo-loading" role="status">{t("Loading farm overview…")}</p>}
    {current?.error && <div className="fo-overview-error" role="alert"><p>{t("Farm overview could not be loaded.")} {current.error}</p>
      <button type="button" className="fd-button fd-outline" onClick={() => setRetry(v => v + 1)}>{t("Retry")}</button></div>}
    {row && <>
      <div className="fo-overview-grid">
        <article className="fo-overview-card fo-area-card">
          <div className="fo-card-heading"><span className="fo-card-icon"><OverviewIcon name="area" /></span><h3>{t("My farm area")}</h3></div>
          <strong className="fo-card-value">{displayAmount(row.total_area_acres, lang)} <small>{t("acres")}</small></strong>
          <div className="fo-card-rating"><FarmerStars row={row} lang={lang} /><span>{t("Area rating")}</span></div>
          <div className="fo-card-bottom"><span>{displayAmount(row.total_farms, lang)} {t("farms")}</span>
            <button type="button" disabled={busy} onClick={onManageFarms}>{t("Manage farms")} →</button></div>
        </article>
        <article className="fo-overview-card">
          <div className="fo-card-heading"><span className="fo-card-icon fo-icon-gold"><OverviewIcon name="crop" /></span><h3>{t("Active crops")}</h3></div>
          <strong className="fo-card-value">{displayAmount(row.active_crops, lang)}</strong>
          <p className="fo-card-hint">{row.crops_missing_area > 0 ? t("Some planted areas are not recorded.") : `${t("Planted area")}: ${displayAmount(row.planted_area_acres, lang)} ${t("acres")}`}</p>
          <div className="fo-card-bottom"><span>{displayAmount(row.total_crops, lang)} {t("crop records")}</span>
            <button type="button" disabled={busy} onClick={onOpenCrops}>{t("View crops")} →</button></div>
        </article>
        <article className="fo-overview-card">
          <div className="fo-card-heading"><span className="fo-card-icon"><OverviewIcon name="harvest" /></span><h3>{t("Next harvest")}</h3></div>
          <strong className={`fo-card-value fo-card-date${date ? "" : " fo-card-unset"}`}>{date || t("Not planned")}</strong>
          <p className="fo-card-hint">{Number(row.expected_quantity_kg) > 0 ? `${t("Expected harvest (kg)")}: ${displayAmount(row.expected_quantity_kg, lang)}` : t("Add expected details in your crop record.")}</p>
          <div className="fo-card-bottom"><span>{t("Estimated from active crops")}</span></div>
        </article>
        <article className="fo-overview-card">
          <div className="fo-card-heading"><span className="fo-card-icon fo-icon-red"><OverviewIcon name="tasks" /></span><h3>{t("Upcoming Tasks")}</h3></div>
          <strong className="fo-card-value">{displayAmount(taskCount, lang)}</strong>
          <p className="fo-card-hint">{taskCount == null ? t("Checking reminders…") : taskCount === 0 ? t("No pending tasks") : t("Saved crop care reminders")}</p>
          <div className="fo-card-bottom"><button type="button" disabled={busy} onClick={onOpenReminders}>{t("View all reminders")} →</button></div>
        </article>
      </div>
      <details className="fo-overview-details">
        <summary><span><strong>{t("Detailed farm statistics")}</strong><small>{t("Area, stock and recorded harvests")}</small></span>
          <span className="fo-detail-preview">{Number(row.stock_on_hand_kg) > 0 && `${t("Available")}: ${displayAmount(row.available_kg, lang)} kg`}</span><span className="fo-chevron" aria-hidden="true">⌄</span></summary>
        <div className="fo-overview-detail-body"><Metrics row={row} t={t} lang={lang} />
          {row.crops_missing_area > 0 && <p className="fo-data-note">{t("Update planted area for older crop records.")} ({row.crops_missing_area})</p>}
          <p className="fe-note">{t("Expected quantities are estimates. Stock is recorded separately after receipt.")}</p></div>
      </details>
    </>}
  </section>;
}

export default function AdminFarmOperations({ lang = "en" }) {
  const t = s => lang === "ta" ? tamilText(s) : s;
  const [result, setResult] = useState(null);
  const [offset, setOffset] = useState(0);
  const [revision, setRevision] = useState(0);
  const [search, setSearch] = useState("");
  const key = `${offset}:${revision}`;
  const current = result?.key === key ? result : null;
  const rows = current?.rows || [];
  const query = search.trim().toLocaleLowerCase();
  const visible = rows.filter(row => `${row.farmer_name} ${row.farmer_id}`.toLocaleLowerCase().includes(query))
    .sort((a, b) => Number(b.total_farms > 0) - Number(a.total_farms > 0));
  useEffect(() => {
    const controller = new AbortController();
    apiRequest(`/admin/farmer-operations?offset=${offset}&limit=10`, { signal: controller.signal })
      .then(rows => { if (!controller.signal.aborted) setResult({ key, rows }); })
      .catch(error => { if (!controller.signal.aborted) setResult({ key, error: error.message }); });
    return () => controller.abort();
  }, [offset, revision, key]);
  return <section className="fo-panel fo-admin-operations">
    <div className="fo-admin-heading"><div><span className="fo-kicker">{t("FARMER DIRECTORY")}</span>
      <h2>{t("Farmers and their farms")}</h2><p>{t("Farm records, area ratings and harvest activity.")}</p></div>
      <button type="button" className="fo-refresh" disabled={!current} onClick={() => setRevision(v => v + 1)}>{t("Refresh")}</button></div>
    <div className="fo-directory-toolbar"><label><span>{t("Search this page")}</span>
      <input type="search" value={search} placeholder={t("Farmer name or ID")} onChange={event => setSearch(event.target.value)} /></label>
      {current && !current.error && <p>{rows.length} {t("farmers on this page")}</p>}</div>
    <p className="fo-directory-note">{t("Farmers with farm records appear first on this page.")}</p>
    {!current && <p className="fo-loading" role="status">{t("Loading farmers…")}</p>}
    {current?.error && <p className="fo-directory-error" role="alert">{current.error}</p>}
    {current && !current.error && !visible.length && <p className="fo-directory-empty">{t(query ? "No matching farmers on this page." : "No farmers on this page.")}</p>}
    <div className="fo-directory-list">{visible.map(row => <details key={row.farmer_id} className="fo-farmer fo-farmer-card">
      <summary>
        <span className="fo-farmer-person"><span className="fo-farmer-avatar" aria-hidden="true">{String(row.farmer_name || "?").trim().slice(0, 1)}</span>
          <span className="fo-farmer-name"><strong>{row.farmer_name}</strong><small>{t("Farmer")} #{row.farmer_id}</small></span></span>
        <span className="fo-farmer-area"><small>{t("Farm area")}</small><strong>{displayAmount(row.total_area_acres, lang)} {t("acres")}</strong>
          <span>{displayAmount(row.total_farms, lang)} {t("farms")} · {displayAmount(row.active_crops, lang)} {t("Active crops")}</span></span>
        <span className="fo-farmer-rating"><small>{t("Area rating")}</small><FarmerStars row={row} lang={lang} /></span>
        <span className={`fo-status-pill ${row.is_active ? "is-active" : "is-inactive"}`}>{t(row.is_active ? "Active" : "Inactive")}</span>
        <span className="fo-chevron" aria-hidden="true">⌄</span>
      </summary>
      <div className="fo-farmer-body">
        {!row.total_farms && <p className="fo-data-note">{t("This farmer has not added a farm yet.")}</p>}
        <Metrics row={row} t={t} lang={lang} />
        {row.farms.map(f => <article key={f.id} className="fo-farm-record"><strong>{f.name}</strong>
          <p>{f.district} · {f.location} · {areaText(f, "area", lang)}</p>
          <p>{t("Land type")}: {t(f.land_type || "Not recorded")} · {t("Soil type")}: {f.soil_type || t("Not recorded")}</p>
          <p>{t("Water source")}: {f.water_source || t("Not recorded")} · {t("Irrigation method")}: {f.irrigation_method || t("Not recorded")}</p>
          <EquipmentSummary value={f.equipment} lang={lang} />
        </article>)}
        <CropHarvestHistory row={row} lang={lang} />
      </div>
    </details>)}</div>
    <div className="fo-actions fo-directory-pagination"><button type="button" disabled={!offset || !current} onClick={() => setOffset(v => Math.max(0, v - 10))}>{t("Previous")}</button>
      <button type="button" disabled={rows.length < 10 || !current} onClick={() => setOffset(v => v + 10)}>{t("Next")}</button></div>
    <StageSchedules lang={lang} />
  </section>;
}

function CropHarvestHistory({ row, lang }) {
  const ta = lang === "ta";
  const t = s => ta ? tamilText(s) : s;
  return <section>
    <h3>{ta ? "விதைப்பு மற்றும் அறுவடைப் பதிவுகள்" : "Planting and harvest records"}</h3>
    {!row.crops.length && <p>{ta ? "பயிர் பதிவுகள் இல்லை." : "No crop records."}</p>}
    {row.crops.map(crop => {
      const harvests = row.harvests.filter(harvest => harvest.crop_cycle_id === crop.id);
      return <article key={crop.id} className="fo-notification">
        <strong>{crop.variety_name || `${t("Crop")} #${crop.variety_id}`} · {t("Crop")} #{crop.id}</strong>
        <p>{ta ? "பண்ணை" : "Farm"}: {crop.farm_name || `#${crop.farm_id}`} · #{crop.farm_id}</p>
        <p>{t("Planting date")}: {crop.planting_date} · {ta ? "பயிரிட்ட அளவு" : "Planted area"}: {areaText(crop, "planted_area", lang)}</p>
        <p>{t("Estimated stage")}: {t(crop.growth_stage)} · {crop.age_days} {t("days")} · {t(crop.is_closed ? "Closed" : "Active")}</p>
        <p>{t("Expected harvest date")}: {number(crop.expected_harvest_date)} · {number(crop.expected_quantity_kg)} kg</p>
        <small>{ta ? "பயிர் பதிவு உருவாக்கிய நேரம்" : "Crop record created"}: {crop.created_at}</small>
        {!harvests.length && <p>{ta ? "இந்தப் பயிருடன் இணைந்த அறுவடைப் பதிவு இல்லை." : "No harvest recorded for this crop."}</p>}
        {harvests.map(harvest => <details key={harvest.id} className="fo-notification">
          <summary>{t("Harvest")} #{harvest.id} · {harvest.harvest_date} · {harvest.total_quantity_kg} kg · {t(harvest.status)}</summary>
          <p>{ta ? "இணைக்கப்பட்ட பயிர்" : "Linked crop"}: #{harvest.crop_cycle_id} · {harvest.variety_name || crop.variety_name}</p>
          <p>{ta ? "விதைத்த தேதி" : "Planting date"}: {harvest.planting_date || crop.planting_date} · {t("Harvest date")}: {harvest.harvest_date}</p>
          <p>{ta ? "அறுவடைப் பதிவு உருவாக்கிய நேரம்" : "Harvest record created"}: {harvest.created_at}</p>
          <ProductQuality stock={harvest} lang={lang} />
          {harvest.notes && <p>{t("Notes")}: {harvest.notes}</p>}
          {harvest.review_note && <p>{ta ? "Admin குறிப்பு" : "Admin review note"}: {harvest.review_note}</p>}
        </details>)}
      </article>;
    })}
    <p className="fe-note">{ta ? "இவை farmer பதிவு செய்த விவரங்கள். பொருள் அதே பண்ணையில் விளைந்தது என்பதைப் பெறும் நேரத்தில் Admin சரிபார்க்க வேண்டும்." : "These details are farmer records. Verify the produce origin when receiving the harvest."}</p>
  </section>;
}

function StageSchedules({ lang }) {
  const t = s => lang === "ta" ? tamilText(s) : s;
  const [rows, setRows] = useState([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [revision, setRevision] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    (async () => {
      const all = [];
      for (let offset = 0; ; offset += 100) {
        const page = await apiRequest(`/crop-varieties?offset=${offset}&limit=100`, { signal: controller.signal });
        all.push(...page); if (page.length < 100) break;
      }
      if (!controller.signal.aborted) setRows(all);
    })().catch(err => { if (!controller.signal.aborted) setError(err.message); });
    return () => controller.abort();
  }, [revision]);
  async function save(event, id) {
    event.preventDefault(); if (busy) return; setBusy(true); setError("");
    try {
      const text = String(new FormData(event.currentTarget).get("schedule") || "").trim();
      const schedule = text ? text.split("\n").map(line => {
        const [day, ...name] = line.split(":");
        return { start_day: Number(day.trim()), label: name.join(":").trim() };
      }) : null;
      await apiRequest(`/crop-varieties/${id}`, { method: "PATCH", body: JSON.stringify({ growth_schedule: schedule }) });
      setRevision(v => v + 1);
    } catch (err) { setError(err.message); } finally { setBusy(false); }
  }
  return <details className="fo-farmer"><summary>{t("Variety growth schedules")}</summary>
    <p>{t("Use an agronomist-approved schedule for each variety. Start at day 0. Enter one day:stage per line. Leave empty to clear.")}</p>
    {error && <p role="alert">{error}</p>}
    {rows.map(row => <form key={`${row.id}-${revision}`} onSubmit={e => save(e, row.id)}>
      <label>{row.name}<textarea name="schedule" rows={4} defaultValue={(row.growth_schedule || []).map(s => `${s.start_day}: ${s.label}`).join("\n")} /></label>
      <button type="submit" disabled={busy}>{t("Save")}</button>
    </form>)}
  </details>;
}

export function ProductQuality({ stock, lang = "en" }) {
  const t = s => lang === "ta" ? tamilText(s) : s;
  return <details className="fo-quality"><summary>{t("Quality and packing")}</summary>
    <p>{t("Product form")}: {t(stock.product_form || "Not recorded")}</p>
    <p>{t("Harvest date")}: {stock.harvest_date || t("Not recorded")}</p>
    <p>{t("Quality notes")}: {stock.quality_notes || t("Not recorded")}</p>
    <p>{t("Moisture (%)")}: {stock.moisture_percent == null ? t("Not measured") : `${stock.moisture_percent}% · ${stock.moisture_tested_on || ""}`}</p>
    <p>{t("Packing details")}: {stock.packing_details || t("Not recorded")}</p>
    <p>{t("Pack size (kg)")}: {stock.pack_size_kg || t("Loose / not specified")}</p>
    {[stock.product_image_url, stock.packing_image_url].filter(Boolean).map((src, i) => /^https:\/\//.test(src) && <img key={`${i}-${src}`} src={src} alt={t(i === 0 ? "Millet photo" : "Packing photo")} loading="lazy" referrerPolicy="no-referrer" />)}
  </details>;
}


export function HarvestPhotos({ harvest, lang = "en", onChanged }) {
  const t = s => lang === "ta" ? tamilText(s) : s;
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function upload(event, kind) {
    const file = event.target.files?.[0]; event.target.value = "";
    if (!file || busy) return;
    if (file.size > 5 * 1024 * 1024) { setError(t("Image size must not exceed 5 MB.")); return; }
    setBusy(true); setError("");
    try {
      const body = new FormData(); body.append("file", file);
      await apiRequest(`/harvests/${harvest.id}/images/${kind}`, { method: "PUT", body });
      await onChanged?.();
    } catch (err) { setError(err.message); } finally { setBusy(false); }
  }
  return <details className="fo-quality"><summary>{t("Millet and packing photos")}</summary>
    {["product", "packing"].map(kind => <label key={kind}>
      {t(kind === "product" ? "Millet photo" : "Packing photo")}
      <input type="file" accept="image/jpeg,image/png,image/webp" disabled={busy} onChange={e => upload(e, kind)} />
    </label>)}
    {busy && <p role="status">{t("Uploading…")}</p>}
    {error && <p role="alert">{error}</p>}
  </details>;
}
