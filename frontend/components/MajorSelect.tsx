/*
 * THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
 * A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
 * - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li
 */

"use client";

import catalog from "@/data/undergraduate-programs.json";

const schools = [...new Set(catalog.programs.map(program => program.school))];
const majorNames = new Set(catalog.programs.map(program => program.name));

export function MajorSelect({ value, onChange, required = false }: {
  value: string; onChange: (major: string) => void; required?: boolean;
}) {
  const hasPreviousValue = Boolean(value && value !== "Undecided" && !majorNames.has(value));
  return <select name="major" required={required} value={value} onChange={event => onChange(event.target.value)}>
    <option value="" disabled={required}>Select your major</option>
    <option value="Undecided">Undecided / Exploring</option>
    {hasPreviousValue && <optgroup label="Previously saved"><option value={value}>{value} (previously saved)</option></optgroup>}
    {schools.map(school => <optgroup key={school} label={school}>
      {catalog.programs.filter(program => program.school === school)
        .sort((a, b) => a.name.localeCompare(b.name))
        .map(program => <option key={program.name} value={program.name}>{program.name}</option>)}
    </optgroup>)}
  </select>;
}
