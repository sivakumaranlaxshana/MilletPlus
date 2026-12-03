import { useState } from "react";
import { AREA_UNITS } from "./landArea.js";

export default function LandArea({
  record = {},
  prefix = "area",
  lang = "en",
}) {
  const ta = lang === "ta";

  const [unit, setUnit] = useState(
    record[`${prefix}_unit`] || "acre",
  );

  const [value, setValue] = useState(
    record[`${prefix}_value`] ??
      record[`${prefix}_acres`] ??
      "",
  );

  const selected =
    AREA_UNITS.find(([id]) => id === unit) ||
    AREA_UNITS[0];

  const acres = Number(value) / selected[1];

  return (
    <section className="fe-area fd-span-all">
      <h3>
        {ta
          ? prefix === "area"
            ? "பண்ணையின் நில அளவு"
            : "பயிரிட்ட நில அளவு"
          : prefix === "area"
            ? "Farm area"
            : "Planted area"}
      </h3>

      <div className="fd-form-grid">
        <label>
          {ta ? "அளவு" : "Area value"}

          <input
            type="number"
            name={`${prefix}_value`}
            value={value}
            onChange={(event) =>
              setValue(event.target.value)
            }
            min="0.00000001"
            max="99999999.99999999"
            step="0.00000001"
            required
          />
        </label>

        <label>
          {ta ? "அளவு அலகு" : "Area unit"}

          <select
            name={`${prefix}_unit`}
            value={unit}
            onChange={(event) =>
              setUnit(event.target.value)
            }
          >
            {AREA_UNITS.map(([id, , en, tamil]) => (
              <option key={id} value={id}>
                {ta ? tamil : en}
              </option>
            ))}
          </select>
        </label>
      </div>

      {value !== "" &&
        Number.isFinite(acres) &&
        acres > 0 && (
          <p className="fe-note">
            {ta
              ? "ஏக்கர் அளவு (தோராயம்)"
              : "Equivalent acres (approx.)"}
            : {Number(acres.toFixed(8))}
          </p>
        )}

      <p className="fe-note">
        {ta
          ? "1 ஏக்கர் = 18 நிலப் பரப்பு = 24 நெல் பரப்பு. அலகை மாற்றினால் உள்ளிட்ட எண்ணின் அலகு மாறும்; எண்ணைத் தானாக மாற்றாது."
          : "1 acre = 18 land parappu = 24 paddy parappu. Changing the unit reinterprets the entered number; it does not convert the number automatically."}
      </p>
    </section>
  );
}