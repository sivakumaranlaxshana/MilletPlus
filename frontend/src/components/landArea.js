export const AREA_UNITS = [
  ["acre", 1, "Acres", "ஏக்கர்"],
  ["land_parappu", 18, "Land parappu", "நிலப் பரப்பு"],
  ["paddy_parappu", 24, "Paddy parappu", "நெல் பரப்பு"],
];

const displayNumber = (value) =>
  Number.isFinite(Number(value))
    ? String(Number(value))
    : "—";

export function areaText(
  record,
  prefix = "area",
  lang = "en",
) {
  const acres = record[`${prefix}_acres`];

  if (acres == null) return "—";

  const unit =
    AREA_UNITS.find(
      ([id]) => id === record[`${prefix}_unit`],
    ) || AREA_UNITS[0];

  const value = record[`${prefix}_value`] ?? acres;
  const label = unit[lang === "ta" ? 3 : 2];

  const input = `${displayNumber(value)} ${label}`;

  if (unit[0] === "acre") return input;

  return `${input} (≈ ${displayNumber(acres)} ${
    lang === "ta" ? "ஏக்கர்" : "acres"
  })`;
}