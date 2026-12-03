import { useState } from "react";
import { EQUIPMENT, encodeEquipment, parseEquipment } from "./farmEquipment.js";

export default function FarmEquipment({ value = "", lang = "en" }) {
  const ta = lang === "ta";
  const [selection, setSelection] = useState(() => parseEquipment(value));
  const [changed, setChanged] = useState(false);
  const toggle = (id) => {
    setChanged(true);
    setSelection(previous => ({
      ...previous,
      available: previous.available.includes(id)
        ? previous.available.filter(item => item !== id)
        : [...previous.available, id],
    }));
  };
  const saved = selection.legacy && !changed
    ? value
    : encodeEquipment(selection.available);
  return <section className="fe-picker fd-span-all">
    <input type="hidden" name="equipment" value={saved || ""} />
    <h3>{ta ? "உபகரணங்கள் மற்றும் வாகனங்கள்" : "Equipment and vehicles"}</h3>
    <p>{ta ? "கிடைக்கும் பொருட்களைத் தேர்வு செய்யுங்கள். எதுவும் இல்லாவிட்டால் காலியாக விடலாம்." : "Select available items. Leave empty if none are available."}</p>
    <fieldset className="fe-group">
        <legend>{ta ? "கிடைக்கும் உபகரணங்கள்" : "Available equipment"}</legend>
      <div className="fe-equipment-options">
        {EQUIPMENT.map(([id, name, tamilName]) => <label className="fe-option" key={id}>
          <input type="checkbox" checked={selection.available.includes(id)} onChange={() => toggle(id)} />
          <span>{ta ? tamilName : name}</span>
        </label>)}
      </div>
    </fieldset>
    {selection.legacy && !changed && <p className="fe-note">
      {ta ? "பழைய பதிவு: " : "Previous entry: "}{selection.legacy}
      <br />{ta ? "புதிய பட்டியலில் தேர்வு செய்யும் வரை பழைய பதிவு பாதுகாக்கப்படும்." : "The previous entry is preserved until you make a new selection."}
      <button type="button" onClick={() => { setSelection({ available: [], legacy: "" }); setChanged(true); }}>
        {ta ? "பழைய பதிவை நீக்கவும்" : "Clear previous entry"}
      </button>
    </p>}
  </section>;
}

export function EquipmentSummary({ value, lang = "en" }) {
  const ta = lang === "ta";
  const data = parseEquipment(value);
  if (data.legacy) return <p>{ta ? "பழைய உபகரணப் பதிவு: " : "Previous equipment entry: "}{data.legacy}</p>;
  const label = ids => ids.map(id => {
    const item = EQUIPMENT.find(row => row[0] === id);
    return item[ta ? 2 : 1];
  }).join(", ") || (ta ? "தேர்வு செய்யப்படவில்லை" : "None selected");
  return <div className="fe-summary">
    <p><strong>{ta ? "கிடைக்கும் உபகரணங்கள்" : "Available equipment"}:</strong> {label(data.available)}</p>
  </div>;
}

export function FarmerStars({ row, lang = "en" }) {
  const score = row.area_rating?.score;
  if (!Number.isInteger(score) || score < 0 || score > 5) {
    return <span>{lang === "ta" ? "மதிப்பீடு கிடைக்கவில்லை" : "Rating unavailable"}</span>;
  }
  return <span className="fe-stars" role="img" aria-label={lang === "ta" ? `5-இல் ${score} நட்சத்திரங்கள்` : `${score} out of 5 stars`}>
    <span aria-hidden="true">{"★".repeat(score)}{"☆".repeat(5 - score)}</span>
    <small aria-hidden="true"> {score}/5</small>
  </span>;
}

export function FarmResourceRating({ row, lang = "en" }) {
  const ta = lang === "ta";
  const ranges = ta ? [
    "நிலப்பரப்பு இல்லை: 0★", "0-ஐ விட அதிகம் முதல் 4 ஏக்கர் வரை: 1★",
    "4-ஐ விட அதிகம் முதல் 8 ஏக்கர் வரை: 2★", "8-ஐ விட அதிகம் முதல் 12 ஏக்கர் வரை: 3★",
    "12-ஐ விட அதிகம் முதல் 16 ஏக்கர் வரை: 4★", "16 ஏக்கருக்கு மேல்: 5★",
  ] : [
    "No farm area: 0 stars", "Above 0 through 4 acres: 1 star",
    "Above 4 through 8 acres: 2 stars", "Above 8 through 12 acres: 3 stars",
    "Above 12 through 16 acres: 4 stars", "Above 16 acres: 5 stars",
  ];
  return <section className="fe-rating">
    <strong>{ta ? "நிலப்பரப்பு நட்சத்திரங்கள்" : "Farm area stars"}</strong>
    <div><FarmerStars row={row} lang={lang} /></div>
    <p>{ta ? "மொத்த நில அளவு" : "Total farm area"}: {Number(row.total_area_acres)} {ta ? "ஏக்கர்" : "acres"}</p>
    <p className="fe-note">{ta ? "இந்த நட்சத்திரம் farmer-ன் அனைத்து பண்ணைகளின் மொத்த நிலப்பரப்பை அடிப்படையாகக் கொண்டது. தானியத் தர மதிப்பீடு அல்ல. நில அளவைத் திருத்திச் சேமித்தால் நட்சத்திரமும் புதுப்பிக்கப்படும்." : "Based on total area across this farmer's farms. This is not a grain quality rating. Saving an area change updates the stored stars."}</p>
    {row.area_rating?.updated_at && <p className="fe-note">{ta ? "புதுப்பித்த நேரம்" : "Updated"}: {row.area_rating.updated_at} UTC</p>}
    <details><summary>{ta ? "நட்சத்திரங்கள் எப்படிக் கணக்கிடப்படுகின்றன?" : "How are stars calculated?"}</summary>
      <ul>{ranges.map(label => <li key={label}>{label}</li>)}</ul>
      <p>{ta ? "1 ஏக்கர் = 18 நிலப் பரப்பு = 24 நெல் பரப்பு. அனைத்து அளவுகளும் ஏக்கராக மாற்றிக் கணக்கிடப்படும்." : "1 acre = 18 land parappu = 24 paddy parappu. All areas are converted to acres before calculating stars."}</p>
    </details>
  </section>;
}