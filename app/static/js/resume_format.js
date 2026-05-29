function formatExperiencePeriod(exp) {
    if (exp.duration) return exp.duration;
    const start = exp.start || "?";
    const end = exp.end || "по н.в.";
    return `${start} – ${end}`;
}

function formatExperienceIndustry(exp) {
    if (!exp.industry) return "—";
    return typeof exp.industry === "object" ? (exp.industry.name || "—") : exp.industry;
}

function formatExperienceLocation(exp) {
    if (exp.location) return exp.location;
    if (exp.area) {
        return typeof exp.area === "object" ? (exp.area.name || "—") : exp.area;
    }
    return "—";
}

function formatEducationLine(edu) {
    const place = [edu.name, edu.organization].filter(Boolean).join(", ") || "Учебное заведение";
    const spec = edu.result || "—";
    const year = edu.year || "год не указан";
    return `${place} — ${spec} (${year})`;
}
