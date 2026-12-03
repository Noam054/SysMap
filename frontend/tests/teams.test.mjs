// Grouping the Diagram tab's systems by team (js/teams.js).
import assert from "node:assert/strict";
import { test } from "node:test";

import { NO_TEAM, filterByTeam, groupByTeam } from "../js/teams.js";

const SEC = { id: 1, name: "security" };
const NET = { id: 2, name: "Network" };
const models = [{ system: "Mail" }, { system: "ePO" }, { system: "Firewall" }, { system: "AV" }, { system: "Wiki" }, null];
const systems = [
  { name: "ePO", team: SEC },
  { name: "AV", team: SEC },
  { name: "Firewall", team: NET },
  { name: "Mail", team: null },
  // "Wiki" has no row at all: no team either
];

test("groups by team name (ignoring case), No team last, systems by name", () => {
  const groups = groupByTeam(models, systems);
  assert.deepEqual(groups.map((g) => g.label), ["Network", "security", NO_TEAM]);
  assert.deepEqual(groups.map((g) => g.models.map((m) => m.system)), [["Firewall"], ["AV", "ePO"], ["Mail", "Wiki"]]);
  assert.equal(groups[2].team, null);
});

test("only teams that own a listed system appear; nothing to group gives no groups", () => {
  assert.deepEqual(groupByTeam([{ system: "ePO" }], systems).map((g) => g.label), ["security"]);
  assert.deepEqual(groupByTeam([], systems), []);
  assert.deepEqual(groupByTeam([{ system: "X" }], undefined).map((g) => g.label), [NO_TEAM]);
});

test("filter: all, a team id (number or text), or no team", () => {
  const groups = groupByTeam(models, systems);
  assert.equal(filterByTeam(groups, "all").length, 3);
  assert.deepEqual(filterByTeam(groups, 1).map((g) => g.label), ["security"]);
  assert.deepEqual(filterByTeam(groups, "2").map((g) => g.label), ["Network"]);
  assert.deepEqual(filterByTeam(groups, "none").map((g) => g.label), [NO_TEAM]);
  assert.deepEqual(filterByTeam(groups, "99"), []);
});
