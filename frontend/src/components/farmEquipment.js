export const EQUIPMENT = [
  ["tractor", "Tractor", "டிராக்டர்"],
  ["power_tiller", "Power tiller", "சிறிய உழவு இயந்திரம்"],
  ["trailer", "Tractor trailer", "டிராக்டர் பெட்டி"],
  ["water_pump", "Water pump", "நீர் பம்ப்"],
  ["sprayer", "Sprayer", "தெளிப்பான்"],
  ["seed_drill", "Seed drill", "விதைக்கும் இயந்திரம்"],
  ["weeder", "Weeder", "களை அகற்றும் கருவி"],
  ["harvester", "Harvester", "அறுவடை இயந்திரம்"],
  ["thresher", "Thresher", "கதிரடிக்கும் இயந்திரம்"],
  ["transport", "Goods transport vehicle", "சரக்கு வாகனம்"],
];

const IDS = new Set(EQUIPMENT.map(([id]) => id));
const valid = (list) => Array.isArray(list) && list.every(id => IDS.has(id));

export function encodeEquipment(available = []) {
  if (!valid(available)) throw new Error("Invalid equipment selection.");
  return JSON.stringify({ v: 2, available: [...new Set(available)] });
}

export function parseEquipment(value) {
  const raw = typeof value === "string" ? value.trim() : "";
  if (!raw) return { available: [], legacy: "" };
  try {
    const data = JSON.parse(raw);
    if (data?.v === 2 && valid(data.available)) {
      return { available: [...new Set(data.available)], legacy: "" };
    }
    if (data?.v === 1 && valid(data.owned) && valid(data.rented)) {
      return { available: [...new Set([...data.owned, ...data.rented])], legacy: "" };
    }
  } catch { /* Older free-text records remain readable and are preserved. */ }
  return { available: [], legacy: raw };
}