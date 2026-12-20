import getpass, os, sys
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User, Group
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction
from core.models import Policy


class Command(BaseCommand):
    @transaction.atomic
    def handle(self, **opts):
        if Policy.objects.exists():
            return
        for role in ["Administrator", "Security Analyst", "Viewer"]:
            Group.objects.get_or_create(name=role)
        prompt = (
            input
            if os.getenv("ZD_TEST_DB") and not sys.stdin.isatty()
            else getpass.getpass
        )
        print("First start - Choose a password for username admin. Input is hidden.")
        while True:
            pw = prompt("New password: ")
            try:
                validate_password(pw, User(username="admin"))
            except ValidationError as ex:
                print(*ex.messages)
                continue
            if pw == prompt("Repeat password: "):
                break
            print("Passwords did not match.")
        u = User.objects.create_user("admin", password=pw)
        u.groups.add(Group.objects.get(name="Administrator"))
        Policy.objects.create(pk=1, cuts=[25, 50, 75])
        print("Created admin. Use Settings to add other users.")
