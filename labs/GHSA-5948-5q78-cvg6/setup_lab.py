"""Seed a pretalx lab: organiser, event with the CfP Resources field on, speaker + one proposal.

Run with: PRETALX_CONFIG_FILE=... python -m pretalx shell --unsafe-disable-scopes < setup_lab.py   (LAB USE ONLY)
"""
import datetime as dt

from django.utils.timezone import now
from django_scopes import scopes_disabled

from pretalx.event.models import Event, Organiser, Team
from pretalx.person.models import User
from pretalx.submission.models import Submission

with scopes_disabled():
    orga = User.objects.filter(email="organiser@lab.test").first() or User.objects.create_user(
        email="organiser@lab.test", password="lab-organiser-pw", name="Lab Organiser")
    orga.is_administrator = True
    orga.save()
    speaker = User.objects.filter(email="speaker@lab.test").first() or User.objects.create_user(
        email="speaker@lab.test", password="lab-speaker-pw", name="Lab Speaker")
    org, _ = Organiser.objects.get_or_create(slug="lab", defaults={"name": "Lab Org"})
    team, _ = Team.objects.get_or_create(organiser=org, name="Organisers", defaults=dict(
        all_events=True, can_create_events=True, can_change_teams=True,
        can_change_organiser_settings=True, can_change_event_settings=True, can_change_submissions=True))
    team.members.add(orga)
    ev = Event.objects.filter(slug="labcon").first()
    if not ev:
        ev = Event.objects.create(organiser=org, name="LabCon", slug="labcon", email="orga@lab.test",
                                  date_from=(now() + dt.timedelta(days=60)).date(),
                                  date_to=(now() + dt.timedelta(days=61)).date())
    if hasattr(ev, "build_initial_data"):
        ev.build_initial_data()
    else:  # 2026.2.0 moved event setup into a domain module
        from pretalx.event.domain.event import initialise_event
        initialise_event(ev)
    ev.refresh_from_db()
    ev.cfp.fields["resources"] = {"visibility": "optional"}
    ev.cfp.deadline = now() + dt.timedelta(days=30)
    ev.cfp.save()
    ev.is_public = True
    ev.save()
    for code, title in [("XSSLAB", "Lab talk"), ("BENIGN", "Benign talk")]:
        sub = Submission.all_objects.filter(event=ev, code=code).first()
        if not sub:
            sub = Submission(event=ev, code=code, title=title, submission_type=ev.cfp.default_type,
                             abstract="A normal abstract.", state="submitted")
            sub.save()
        sub.speakers.add(speaker.get_speaker(ev))
        print("LAB_SUBMISSION", sub.code)
