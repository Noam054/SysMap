"""Questionnaire v6: every site is an "Add site" block, and which site is the primary is asked at the end; every
other site acts as a DR site. Skipping steps may also change a DNS record or a database. Mirrors
frontend/tests/v6.test.mjs."""
import json
import unittest
from pathlib import Path

from app.core.normalize import normalize
from app.core.schema_check import check_definition
from app.core.validation import choice_options, validate_answers

DEF = json.loads((Path(__file__).parent.parent / "questionnaires" / "system-basic.v6.json").read_text())
Q = {q["id"]: q for q in DEF["questions"]}
SITE = {q["id"]: q for q in Q["sites"]["item"]}
STEP = {q["id"]: q for q in Q["skipping"]["item"]}
OUT = Q["connections"]["item"][2]["options"][0]
OFF, ON, STOP, START, LB, DNS, FAILOVER, QUEUES, CHECK, NOTIFY, OTHER = STEP["action"]["options"]

OFEK = {
    "site": "Ofek",
    "segments": [{"name": "Core", "subnet": "10.1.1.0/24"}, {"name": "App", "subnet": "10.1.2.0/24"}],
    "servers": [
        {"name": "core-1", "role": "app", "os": "Windows", "segment": "Core", "standby": False},
        {"name": "app-1", "role": "app", "os": "Windows", "segment": "App", "standby": False},
    ],
}
SAPIR = {
    "site": "Sapir",
    "segments": [{"name": "Core", "subnet": "10.2.1.0/24"}],
    "servers": [{"name": "core-1", "role": "app", "os": "Windows", "segment": "Core", "standby": True}],
}
GOOD = {
    "system_name": "ePO",
    "sites": [OFEK, SAPIR],
    "connections": [
        {"from": ["App (Ofek)"], "to": ["Core (Ofek)", "Core (Sapir)"], "direction": OUT, "protocol": "HTTPS", "ports": "443"},
    ],
    "skipping": [{"action": OFF, "servers": ["core-1 (Ofek)"]}, {"action": ON, "servers": ["core-1 (Sapir)"]}],
    "primary_site": "Ofek",
}


def copy():
    return json.loads(json.dumps(GOOD))


class V6Tests(unittest.TestCase):
    def test_file_is_valid(self):
        self.assertEqual(check_definition(DEF), [])
        self.assertEqual([q["id"] for q in DEF["questions"]],
                         ["system_name", "sites", "connections", "skipping", "primary_site"])
        self.assertTrue(all(Q[x].get("collapsible") is False for x in ("sites", "connections", "skipping")))
        self.assertEqual(Q["skipping"]["create_label"], "Create skipping process")
        self.assertEqual(STEP["servers"].get("multiple"), True)  # several servers in one step
        self.assertTrue(all(SITE[x].get("collapsible") is False for x in ("segments", "servers")))

    def test_answers_are_valid(self):
        self.assertEqual(validate_answers(DEF, GOOD), [])

    def test_at_least_one_site(self):
        self.assertIn("sites: is required", validate_answers(DEF, {"system_name": "x"}))

    def test_the_primary_site_is_one_of_the_sites_given(self):
        self.assertEqual(choice_options(Q["primary_site"], GOOD), ["Ofek", "Sapir"])
        a = copy()
        a["primary_site"] = "Mazpen"  # a site with no block
        self.assertTrue(validate_answers(DEF, a)[0].startswith("primary_site: must be one of"))

    def test_a_site_is_given_once(self):
        frames = [(Q["sites"]["item"], GOOD["sites"][1])]
        self.assertEqual(choice_options(SITE["site"], GOOD, frames), ["Sapir", "Mazpen"])

    def test_model(self):
        m = normalize(GOOD)
        self.assertEqual(m["sites"], ["Ofek", "Sapir"])
        self.assertEqual((m["dr_site"], m["dr_sites"]), ("Sapir", ["Sapir"]))
        self.assertEqual([s["key"] for s in m["segments"]], ["Core (Ofek)", "App (Ofek)", "Core (Sapir)"])
        self.assertEqual([s["key"] for s in m["servers"] if s.get("off")], ["core-1 (Sapir)"])
        self.assertEqual([(c["from"], c["to"]) for c in m["connections"]],
                         [("App (Ofek)", "Core (Ofek)"), ("App (Ofek)", "Core (Sapir)")])
        self.assertEqual([s["servers"] for s in m["skipping"]], [["core-1 (Ofek)"], ["core-1 (Sapir)"]])

    def test_the_order_of_the_sites_does_not_matter(self):
        a = copy()
        a["sites"].reverse()
        a["primary_site"] = "Sapir"
        m, n = normalize(GOOD), normalize(a)
        for part in ("servers", "segments"):
            self.assertEqual(sorted(x["key"] for x in m[part]), sorted(x["key"] for x in n[part]))
        self.assertEqual(n["connections"], m["connections"])
        self.assertEqual(n["dr_sites"], ["Ofek"])

    def test_every_site_but_the_primary_is_dr(self):
        a = copy()
        a["sites"].append({"site": "Mazpen", "segments": [], "servers": []})
        self.assertEqual(validate_answers(DEF, a), [])
        self.assertEqual(normalize(a)["dr_sites"], ["Sapir", "Mazpen"])
        self.assertEqual(normalize(a)["sites"], ["Mazpen", "Ofek", "Sapir"])
        del a["primary_site"]  # not picked yet: no DR site either
        self.assertEqual(normalize(a)["dr_sites"], [])

    def test_every_kind_of_step(self):
        a = copy()
        a["skipping"] = [
            {"action": STOP, "servers": ["core-1 (Ofek)", "app-1 (Ofek)"], "service": "Core service"},
            {"action": OFF, "servers": ["core-1 (Ofek)", "app-1 (Ofek)"]},
            {"action": ON, "servers": ["core-1 (Sapir)"]},
            {"action": LB, "balancer": "core-vip", "from_servers": ["core-1 (Ofek)"], "to_servers": ["core-1 (Sapir)"]},
            {"action": FAILOVER, "old_primary": "core-1 (Ofek)", "new_primary": "core-1 (Sapir)"},
            {"action": DNS, "details": "core.corp -> 10.2.1.10"},
            {"action": QUEUES, "details": "move the consumers to Sapir's queue manager"},
            {"action": CHECK, "check": "log in and open a report"},
            {"action": NOTIFY, "notify": "help desk"},
            {"action": OTHER, "details": "copy the license file", "note": "by hand"},
        ]
        self.assertEqual(validate_answers(DEF, a), [])
        steps = normalize(a)["skipping"]
        self.assertEqual([s["action"] for s in steps],
                         ["stop", "off", "on", "lb", "failover", "dns", "queues", "check", "notify", "other"])
        self.assertEqual(steps[0], {"action": "stop", "servers": ["core-1 (Ofek)", "app-1 (Ofek)"], "service": "Core service", "note": ""})
        self.assertEqual(steps[3], {"action": "lb", "balancer": "core-vip", "from": ["core-1 (Ofek)"], "to": ["core-1 (Sapir)"], "note": ""})
        self.assertEqual(steps[4], {"action": "failover", "from": ["core-1 (Ofek)"], "to": ["core-1 (Sapir)"], "note": ""})
        self.assertEqual([s["details"] for s in steps[5:]],
                         ["core.corp -> 10.2.1.10", "move the consumers to Sapir's queue manager", "log in and open a report", "help desk", "copy the license file"])
        self.assertEqual(steps[-1]["note"], "by hand")

    def test_each_step_asks_only_what_it_needs(self):
        a = copy()
        a["skipping"] = [{"action": DNS}, {"action": STOP, "servers": ["core-1 (Ofek)"]}, {"action": FAILOVER, "old_primary": "core-1 (Ofek)", "new_primary": "core-1 (Ofek)"}]
        errors = validate_answers(DEF, a)
        self.assertIn("skipping[0].details: is required", errors)
        self.assertIn("skipping[1].service: is required", errors)
        self.assertTrue(any(e.startswith("skipping[2].new_primary:") for e in errors))  # not the same server
        self.assertFalse(any(e.startswith("skipping[0].servers") for e in errors))
        b = copy()
        b["skipping"][0]["servers"] = []
        self.assertEqual(validate_answers(DEF, b), ["skipping[0].servers: is required"])

    def test_a_step_keeps_the_servers_that_still_exist(self):
        a = copy()
        a["skipping"][0]["servers"] = ["core-1 (Ofek)", "old-1 (Ofek)"]
        a["skipping"].append({"action": OFF, "servers": ["old-2 (Ofek)"]})  # only gone servers: dropped
        self.assertEqual([s["servers"] for s in normalize(a)["skipping"]], [["core-1 (Ofek)"], ["core-1 (Sapir)"]])

    def test_older_answers_have_one_dr_site_at_most(self):
        self.assertEqual(normalize({"primary_site": "Ofek", "dr_site": "Sapir"})["dr_sites"], ["Sapir"])
        self.assertEqual(normalize({"primary_site": "Ofek", "dr_site": "No DR site"})["dr_sites"], [])


if __name__ == "__main__":
    unittest.main()
