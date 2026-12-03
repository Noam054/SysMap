// Grouping the Diagram tab's systems by the team that owns them. Pure functions, tested in tests/teams.test.mjs.

export const NO_TEAM = "No team";

// models: the newest model of each system (GET /api/model); systems: [{name, team: {id, name} | null}]
// (GET /api/systems). Returns [{team: {id, name} | null, label, models}], teams by name, "No team" last.
// Only teams that own at least one of the given systems appear.
export function groupByTeam(models, systems) {
  const teamOf = new Map((systems || []).map((s) => [s.name, s.team || null]));
  const groups = new Map();
  for (const m of models || []) {
    if (!m || !m.system) continue;
    const team = teamOf.get(m.system) || null;
    const id = team ? team.id : null;
    if (!groups.has(id)) groups.set(id, { team, label: team ? team.name : NO_TEAM, models: [] });
    groups.get(id).models.push(m);
  }
  const byName = (a, b) => a.localeCompare(b, undefined, { sensitivity: "base" });
  const list = [...groups.values()];
  list.forEach((g) => g.models.sort((a, b) => byName(a.system, b.system)));
  return list.sort((a, b) => (a.team === null) - (b.team === null) || byName(a.label, b.label));
}

// filter: "all", "none" (systems without a team) or a team id (a number, or its text from a <select>).
export function filterByTeam(groups, filter) {
  if (filter === "all" || filter == null || filter === "") return groups;
  if (filter === "none") return groups.filter((g) => g.team === null);
  return groups.filter((g) => g.team !== null && String(g.team.id) === String(filter));
}
