// Questionnaire v6: every site is an "Add site" block, and which site is the primary is asked at the end; every
// other site acts as a DR site. Skipping steps may also change a DNS record or a database.
// Mirrors backend/tests/test_v6.py, plus the DR badges and the skipping frames in the diagram.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { drSitesOf, layout, renderSvg, skippingFrames, stepText } from "../js/diagram.js";
import { choiceOptions, validate } from "../js/form-logic.js";
import { normalize } from "../js/model.js";

const def = JSON.parse(
  readFileSync(new URL("../../backend/questionnaires/system-basic.v6.json", import.meta.url), "utf-8"),
);
const Q = Object.fromEntries(def.questions.map((q) => [q.id, q]));
const SITE = Object.fromEntries(Q.sites.item.map((q) => [q.id, q]));
const STEP = Object.fromEntries(Q.skipping.item.map((q) => [q.id, q]));
const OUT = Q.connections.item[2].options[0];
const [OFF, ON, STOP, START, LB, DNS, FAILOVER, QUEUES, CHECK, NOTIFY, OTHER] = STEP.action.options;

const GOOD = {
  system_name: "ePO",
  sites: [
    {
      site: "Ofek",
      segments: [{ name: "Core", subnet: "10.1.1.0/24" }, { name: "App", subnet: "10.1.2.0/24" }],
      servers: [
        { name: "core-1", role: "app", os: "Windows", segment: "Core", standby: false },
        { name: "app-1", role: "app", os: "Windows", segment: "App", standby: false },
      ],
    },
    {
      site: "Sapir",
      segments: [{ name: "Core", subnet: "10.2.1.0/24" }],
      servers: [{ name: "core-1", role: "app", os: "Windows", segment: "Core", standby: true }],
    },
  ],
  connections: [
    { from: ["App (Ofek)"], to: ["Core (Ofek)", "Core (Sapir)"], direction: OUT, protocol: "HTTPS", ports: "443" },
  ],
  skipping: [{ action: OFF, servers: ["core-1 (Ofek)"] }, { action: ON, servers: ["core-1 (Sapir)"] }],
  primary_site: "Ofek",
};
const copy = () => structuredClone(GOOD);

test("the file: sites first, the primary site last, lists as buttons", () => {
  assert.deepEqual(def.questions.map((q) => q.id), ["system_name", "sites", "connections", "skipping", "primary_site"]);
  assert.ok(["sites", "connections", "skipping"].every((x) => Q[x].collapsible === false));
  assert.equal(Q.skipping.create_label, "Create skipping process");
  assert.ok(["segments", "servers"].every((x) => SITE[x].collapsible === false));
});

test("the answers are valid; at least one site", () => {
  assert.deepEqual(validate(def.questions, GOOD), []);
  assert.ok(validate(def.questions, { system_name: "x" }).some((e) => e.path === "sites" && e.message === "This answer is required"));
});

test("the primary site is one of the sites given", () => {
  assert.deepEqual(choiceOptions(Q.primary_site, GOOD), ["Ofek", "Sapir"]);
  assert.equal(validate(def.questions, { ...copy(), primary_site: "Mazpen" })[0].path, "primary_site");
  const frames = [{ questions: Q.sites.item, row: GOOD.sites[1] }];
  assert.deepEqual(choiceOptions(SITE.site, GOOD, frames), ["Sapir", "Mazpen"]);
});

test("the model", () => {
  const m = normalize(GOOD);
  assert.deepEqual(m.sites, ["Ofek", "Sapir"]);
  assert.deepEqual([m.dr_site, m.dr_sites], ["Sapir", ["Sapir"]]);
  assert.deepEqual(m.segments.map((s) => s.key), ["Core (Ofek)", "App (Ofek)", "Core (Sapir)"]);
  assert.deepEqual(m.servers.filter((s) => s.off).map((s) => s.key), ["core-1 (Sapir)"]);
  assert.deepEqual(m.connections.map((c) => [c.from, c.to]), [["App (Ofek)", "Core (Ofek)"], ["App (Ofek)", "Core (Sapir)"]]);
  assert.deepEqual(m.skipping.map((s) => s.servers), [["core-1 (Ofek)"], ["core-1 (Sapir)"]]);
});

test("the order of the sites does not matter", () => {
  const a = copy();
  a.sites.reverse();
  a.primary_site = "Sapir";
  const m = normalize(GOOD);
  const n = normalize(a);
  for (const part of ["servers", "segments"]) assert.deepEqual(n[part].map((x) => x.key).sort(), m[part].map((x) => x.key).sort());
  assert.deepEqual(n.connections, m.connections);
  assert.deepEqual(n.dr_sites, ["Ofek"]);
});

test("every site but the primary is DR, each with its badge", () => {
  const a = copy();
  a.sites.push({ site: "Mazpen", segments: [], servers: [] });
  assert.deepEqual(validate(def.questions, a), []);
  const m = normalize(a);
  assert.deepEqual(m.dr_sites, ["Sapir", "Mazpen"]);
  assert.deepEqual(m.sites, ["Mazpen", "Ofek", "Sapir"]);
  assert.deepEqual(layout([m], { showSystems: false }).sites.filter((s) => s.dr).map((s) => s.name), ["Mazpen", "Sapir"]);
  // models saved before v6 have one "dr_site"
  assert.deepEqual(drSitesOf({ dr_site: "Sapir" }), ["Sapir"]);
  assert.deepEqual(normalize({ primary_site: "Ofek", dr_site: "No DR site" }).dr_sites, []);
});

test("every kind of step, and each asks only what it needs", () => {
  const a = copy();
  a.skipping = [
    { action: STOP, servers: ["core-1 (Ofek)", "app-1 (Ofek)"], service: "Core service" },
    { action: LB, balancer: "core-vip", from_servers: ["core-1 (Ofek)"], to_servers: ["core-1 (Sapir)"] },
    { action: FAILOVER, old_primary: "core-1 (Ofek)", new_primary: "core-1 (Sapir)" },
    { action: DNS, details: "core.corp -> 10.2.1.10" },
    { action: QUEUES, details: "move the consumers" },
    { action: CHECK, check: "log in and open a report" },
    { action: NOTIFY, notify: "help desk" },
    { action: OTHER, details: "copy the license file", note: "by hand" },
    { action: START, servers: ["app-1 (Ofek)"], service: "Core service" },
  ];
  assert.deepEqual(validate(def.questions, a), []);
  const steps = normalize(a).skipping;
  assert.deepEqual(steps.map((x) => x.action), ["stop", "lb", "failover", "dns", "queues", "check", "notify", "other", "start"]);
  assert.deepEqual(steps[0], { action: "stop", servers: ["core-1 (Ofek)", "app-1 (Ofek)"], service: "Core service", note: "" });
  assert.deepEqual(steps[1], { action: "lb", balancer: "core-vip", from: ["core-1 (Ofek)"], to: ["core-1 (Sapir)"], note: "" });
  assert.deepEqual(steps[2], { action: "failover", from: ["core-1 (Ofek)"], to: ["core-1 (Sapir)"], note: "" });
  assert.deepEqual(steps.slice(3, 8).map((x) => x.details), ["core.corp -> 10.2.1.10", "move the consumers", "log in and open a report", "help desk", "copy the license file"]);
  assert.equal(stepText(steps[0]), "Stop service: Core service on core-1 (Ofek), app-1 (Ofek)");
  assert.equal(stepText(steps[1]), "Load balancer / VIP: core-vip: core-1 (Ofek) → core-1 (Sapir)");
  assert.equal(stepText({ action: "off", server: "core-1 (Ofek)" }), "Turn off core-1 (Ofek)"); // a model saved by v5

  const b = copy();
  b.skipping = [{ action: DNS }, { action: STOP, servers: ["core-1 (Ofek)"] }];
  assert.deepEqual(validate(def.questions, b).map((e) => e.path), ["skipping[0].details", "skipping[1].service"]);
});

test("the animation: stopped services and drained servers grey out, the primary database moves", () => {
  const a = copy();
  a.sites[1].servers[0].standby = false; // both cores on; the app talks to both
  a.skipping = [
    { action: STOP, servers: ["core-1 (Ofek)"], service: "Core service" },
    { action: LB, balancer: "core-vip", from_servers: ["core-1 (Sapir)"], to_servers: ["core-1 (Ofek)"] },
    { action: START, servers: ["core-1 (Ofek)"], service: "Core service" },
    { action: FAILOVER, old_primary: "core-1 (Ofek)", new_primary: "core-1 (Sapir)" },
    { action: DNS, details: "core.corp -> 10.2.1.10" },
  ];
  const f = skippingFrames(normalize(a));
  assert.equal(f.length, 6);
  assert.deepEqual([...f[0].primaryDb], ["core-1 (Ofek)"]); // primary before its failover
  assert.deepEqual([[...f[1].stoppedServers], f[1].stopped, f[1].touched], [["core-1 (Ofek)"], [0], ["core-1 (Ofek)"]]);
  assert.deepEqual([[...f[2].drainedServers], f[2].stopped], [["core-1 (Sapir)"], [1]]);
  assert.deepEqual([[...f[3].stoppedServers], f[3].started], [[], [0]]);
  assert.deepEqual([...f[4].primaryDb], ["core-1 (Sapir)"]);
  assert.deepEqual([f[5].stopped, f[5].started, f[5].touched], [[], [], []]); // a DNS step changes nothing
  // the picture before skipping shows the primary database's tag
  assert.match(renderSvg([normalize(a)], { showSystems: false }), /class="srv pdb" data-key="core-1 \(Ofek\)"/);
});
