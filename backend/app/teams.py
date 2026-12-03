"""Teams and the systems they own.

Plain functions that take a database session and do not commit: the caller commits, so saving answers and
setting the system's team happen in one transaction. Errors are the small classes below; main.py turns them
into HTTP answers (404, 409, 422).
"""
from sqlalchemy import func

from app.db import Submission, System, Team

NAME_MAX = 100


class NotFound(Exception):
    pass


class Conflict(Exception):
    pass


class Invalid(Exception):
    pass


def _clean_name(name):
    if not isinstance(name, str) or not name.strip():
        raise Invalid("Enter a team name.")
    name = " ".join(name.split())  # trimmed, inner spaces collapsed
    if len(name) > NAME_MAX:
        raise Invalid(f"A team name can have at most {NAME_MAX} characters.")
    return name


def _check_free(db, name, except_id=None):
    q = db.query(Team).filter(func.lower(Team.name) == name.lower())
    if except_id is not None:
        q = q.filter(Team.id != except_id)
    taken = q.first()
    if taken:
        raise Conflict(f"There is already a team called “{taken.name}”.")


def _team(db, team_id):
    team = db.get(Team, team_id) if isinstance(team_id, int) and not isinstance(team_id, bool) else None
    if team is None:
        raise NotFound("Unknown team")
    return team


def _system_names(db):
    """Every system that has answers."""
    return {n for (n,) in db.query(Submission.system_name).distinct()}


def list_teams(db):
    """Every team, by name, with the names of the systems it owns (only systems that still have answers)."""
    existing = _system_names(db)
    owned = {}
    for s in db.query(System).filter(System.team_id.isnot(None)):
        if s.name in existing:
            owned.setdefault(s.team_id, []).append(s.name)
    teams = db.query(Team).all()
    teams.sort(key=lambda t: t.name.lower())
    return [{"id": t.id, "name": t.name, "systems": sorted(owned.get(t.id, []), key=str.lower)} for t in teams]


def create_team(db, name):
    name = _clean_name(name)
    _check_free(db, name)
    team = Team(name=name)
    db.add(team)
    db.flush()
    return {"id": team.id, "name": team.name}


def rename_team(db, team_id, name):
    team = _team(db, team_id)
    name = _clean_name(name)
    _check_free(db, name, except_id=team.id)
    team.name = name
    return {"id": team.id, "name": team.name}


def delete_team(db, team_id):
    team = _team(db, team_id)
    existing = _system_names(db)
    owned = [s.name for s in db.query(System).filter(System.team_id == team.id) if s.name in existing]
    if owned:
        raise Conflict(f"“{team.name}” still owns {len(owned)} system{'s' if len(owned) != 1 else ''}. "
                       "Move its systems to another team first.")
    # Rows of systems deleted earlier may still point at the team: let them go with it.
    db.query(System).filter(System.team_id == team.id).update({"team_id": None})
    db.delete(team)
    return {"id": team.id, "name": team.name}


def set_system_team(db, name, team_id, must_exist=True):
    """Give a system a team, or none (team_id None). must_exist: the system must already have answers
    (False while its first answers are being saved)."""
    if must_exist and name not in _system_names(db):
        raise NotFound("Unknown system")
    team = _team(db, team_id) if team_id is not None else None
    row = db.query(System).filter(System.name == name).first()
    if row is None:
        row = System(name=name)
        db.add(row)
    row.team_id = team.id if team else None
    db.flush()
    return {"name": name, "team": {"id": team.id, "name": team.name} if team else None}


def rename_system(db, old, new):
    """A system was renamed: its team goes with it."""
    db.query(System).filter(System.name == new).delete()  # a leftover row of a deleted system with that name
    db.query(System).filter(System.name == old).update({"name": new})


def delete_system(db, name):
    db.query(System).filter(System.name == name).delete()


def teams_by_system(db):
    """{system name: {"id", "name"}} for every system that has a team."""
    rows = db.query(System.name, Team.id, Team.name).join(Team, System.team_id == Team.id)
    return {name: {"id": tid, "name": tname} for name, tid, tname in rows}


def list_systems(db):
    """Every system that has answers, by name, with its team (None: no team)."""
    teams = teams_by_system(db)
    return [{"name": n, "team": teams.get(n)} for n in sorted(_system_names(db), key=str.lower)]
