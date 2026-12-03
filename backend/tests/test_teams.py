"""Teams and the systems they own (app/teams.py), against an in-memory SQLite database."""
import unittest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import teams
from app.db import Base, Submission, System


def add_answers(db, system):
    db.add(Submission(questionnaire_id="system-basic", questionnaire_version=6, system_name=system,
                      answers={"system_name": system}, normalized={"system": system}))
    db.flush()


class TeamsTest(unittest.TestCase):
    def setUp(self):
        engine = create_engine("sqlite://")
        Base.metadata.create_all(engine)
        self.db = sessionmaker(bind=engine)()

    def tearDown(self):
        self.db.close()

    def test_create_and_list_by_name(self):
        teams.create_team(self.db, "  Network   team ")
        teams.create_team(self.db, "databases")
        self.assertEqual([t["name"] for t in teams.list_teams(self.db)], ["databases", "Network team"])

    def test_names_are_unique_ignoring_case(self):
        teams.create_team(self.db, "Security")
        with self.assertRaises(teams.Conflict):
            teams.create_team(self.db, "SECURITY")

    def test_empty_or_long_name_is_invalid(self):
        for bad in ["", "   ", None, 5, "x" * 101]:
            with self.assertRaises(teams.Invalid):
                teams.create_team(self.db, bad)

    def test_rename(self):
        a = teams.create_team(self.db, "Infra")
        b = teams.create_team(self.db, "Apps")
        self.assertEqual(teams.rename_team(self.db, a["id"], "Infrastructure")["name"], "Infrastructure")
        teams.rename_team(self.db, a["id"], "infrastructure")  # its own name in another case is fine
        with self.assertRaises(teams.Conflict):
            teams.rename_team(self.db, b["id"], "INFRASTRUCTURE")
        with self.assertRaises(teams.NotFound):
            teams.rename_team(self.db, 999, "Other")

    def test_set_and_clear_a_systems_team(self):
        add_answers(self.db, "ePO")
        t = teams.create_team(self.db, "Security")
        self.assertEqual(teams.set_system_team(self.db, "ePO", t["id"])["team"], {"id": t["id"], "name": "Security"})
        self.assertEqual(teams.list_systems(self.db), [{"name": "ePO", "team": {"id": t["id"], "name": "Security"}}])
        self.assertEqual(teams.list_teams(self.db)[0]["systems"], ["ePO"])
        teams.set_system_team(self.db, "ePO", None)
        self.assertEqual(teams.list_systems(self.db), [{"name": "ePO", "team": None}])

    def test_a_system_without_a_row_has_no_team(self):
        add_answers(self.db, "Mail")
        self.assertEqual(teams.list_systems(self.db), [{"name": "Mail", "team": None}])
        self.assertEqual(teams.teams_by_system(self.db), {})

    def test_unknown_system_or_team(self):
        t = teams.create_team(self.db, "Security")
        with self.assertRaises(teams.NotFound):
            teams.set_system_team(self.db, "Nothing", t["id"])
        add_answers(self.db, "ePO")
        with self.assertRaises(teams.NotFound):
            teams.set_system_team(self.db, "ePO", 999)
        with self.assertRaises(teams.NotFound):
            teams.set_system_team(self.db, "ePO", True)  # not a team id

    def test_new_system_can_get_a_team_before_its_answers_are_saved(self):
        t = teams.create_team(self.db, "Security")
        teams.set_system_team(self.db, "New", t["id"], must_exist=False)
        add_answers(self.db, "New")
        self.assertEqual(teams.list_systems(self.db)[0]["team"]["name"], "Security")

    def test_delete_is_blocked_while_the_team_owns_systems(self):
        add_answers(self.db, "ePO")
        sec = teams.create_team(self.db, "Security")
        other = teams.create_team(self.db, "Other")
        teams.set_system_team(self.db, "ePO", sec["id"])
        with self.assertRaises(teams.Conflict):
            teams.delete_team(self.db, sec["id"])
        teams.set_system_team(self.db, "ePO", other["id"])
        teams.delete_team(self.db, sec["id"])
        self.assertEqual([t["name"] for t in teams.list_teams(self.db)], ["Other"])

    def test_renamed_system_keeps_its_team(self):
        add_answers(self.db, "ePO")
        t = teams.create_team(self.db, "Security")
        teams.set_system_team(self.db, "ePO", t["id"])
        self.db.query(Submission).update({"system_name": "ePO 2"})
        teams.rename_system(self.db, "ePO", "ePO 2")
        self.assertEqual(teams.list_systems(self.db), [{"name": "ePO 2", "team": {"id": t["id"], "name": "Security"}}])

    def test_deleted_system_loses_its_row_and_frees_the_team(self):
        add_answers(self.db, "ePO")
        t = teams.create_team(self.db, "Security")
        teams.set_system_team(self.db, "ePO", t["id"])
        self.db.query(Submission).delete()
        teams.delete_system(self.db, "ePO")
        self.assertEqual(self.db.query(System).count(), 0)
        teams.delete_team(self.db, t["id"])  # owns nothing any more
        self.assertEqual(teams.list_teams(self.db), [])

    def test_a_leftover_row_does_not_block_delete(self):
        # A system's answers are gone but its row stayed (e.g. deleted by hand): it no longer counts.
        t = teams.create_team(self.db, "Security")
        teams.set_system_team(self.db, "Gone", t["id"], must_exist=False)
        self.assertEqual(teams.list_teams(self.db)[0]["systems"], [])
        teams.delete_team(self.db, t["id"])
        self.assertIsNone(self.db.query(System).first().team_id)


if __name__ == "__main__":
    unittest.main()
