from datetime import timedelta
import os
from cryptography.fernet import Fernet
from django.db import transaction
from django.db.models import Q
from rest_framework.exceptions import ValidationError
from .models import *
from django.contrib.sessions.models import Session
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer


def cipher():
    return Fernet(os.environ["FILE_KEY"].encode())


def audit(user, detail, i=None):
    Audit.objects.create(operator=str(user), detail=detail, incident=i)


def require(v, msg="Invalid request"):
    if not v:
        raise ValidationError(msg)


def ping():
    transaction.on_commit(
        lambda: async_to_sync(get_channel_layer().group_send)(
            "soc", {"type": "refresh"}
        ),
        robust=True,
    )


def policy():
    return Policy.objects.select_for_update().get(pk=1)


def active():
    return Action.objects.filter(restored=None).filter(
        Q(expires=None) | Q(expires__gt=now())
    )


inspect = "Review host"
controls = {
    inspect: "Compare the recorded usage with expected workloads in System Details. No automatic host changes",
    "Block vault IP": "Deny vault downloads from this direct network peer, including other users sharing its IP",
    "Suspend vault access": "Deny all vault downloads by this account",
    "Restrict file": "Deny every download of this file",
    "Revoke sessions": "Sign this account out of all current console sessions. A new sign-in is required",
    "Rate limit": "Limit vault downloads from this IP to the approved quota per minute",
    "Throttle login": "Refuse new console logins from this IP while the restriction is active",
}


def options(e):
    if e.origin == "Host":
        return [inspect]
    if e.origin == "Authentication":
        return ["Throttle login"]
    return [
        "Suspend vault access",
        "Restrict file",
        "Rate limit",
        "Block vault IP",
        "Revoke sessions",
    ]


def target(e, c):
    if c == inspect:
        return e.source
    if c == "Restrict file":
        return e.resource
    if c in ["Suspend vault access", "Revoke sessions"]:
        return e.user
    return e.source


def detect(e, p, category, risk, c):
    if Incident.objects.filter(
        event__at__gt=now() - timedelta(seconds=60),
        event__source=e.source,
        event__user=e.user,
        event__resource=e.resource,
        category=category,
    ).exists():
        return
    i = Incident.objects.create(
        event=e,
        category=category,
        risk=risk,
        severity=["Low", "Medium", "High", "Critical"][sum(risk >= x for x in p.cuts)],
        control=c,
        minutes=5 if c == "Throttle login" else 30,
    )
    audit("Detector", "Detected", i)


def decision(user, ip, file, probe=None):
    for act in (
        active().exclude(scope__in=["Revoke sessions", "Throttle login"]).order_by("id")
    ):
        expected = {
            "Restrict file": file,
            "Suspend vault access": user,
            "Block vault IP": ip,
            "Rate limit": ip,
        }[act.scope]
        if expected != act.target:
            continue
        if act.scope == "Rate limit":
            n = (
                probe
                if probe != None
                else Event.objects.filter(
                    origin="Vault",
                    status="Allowed",
                    source=ip,
                    at__gt=now() - timedelta(minutes=1),
                ).count()
            )
            if n < act.quota:
                continue
        return "Restricted", act
    r = Resource.objects.get(name=file)
    return ("Allowed" if user in r.authorized else "Unauthorized"), None


def stage(u, i, state):
    i.state = state
    i.save()
    audit(u, state, i)


def signout(name):
    from django.contrib.auth.models import User

    uid = str(User.objects.get(username=name).pk)
    ids = [
        s.pk
        for s in Session.objects.filter(expire_date__gt=now())
        if s.get_decoded().get("_auth_user_id") == uid
    ]
    Session.objects.filter(pk__in=ids).delete()
    return len(ids)


def execute(u, i, p, approval):
    stage(u, i, "Approved")
    e = i.event
    c = i.control
    t = target(e, c)
    try:
        with transaction.atomic():
            require(c in options(e) and c != inspect)
            require(
                not active().filter(scope=c, target=t).exists(),
                "An identical restriction is already active",
            )
            if c == "Revoke sessions":
                require(
                    t != u.username,
                    "Choose another administrator to revoke your sessions",
                )
                n = signout(t)
                require(n > 0, "No active session")
                result = f"{n} sessions removed"
            elif c == "Throttle login":
                require(1 <= i.minutes <= 15, "Login controls require 1–15 minutes")
                result = "Login policy installed"
            else:
                before = decision(e.user, e.source, e.resource, p.limit)[0]
            act = Action.objects.create(
                approval=approval,
                scope=c,
                target=t,
                quota=p.limit,
                expires=(
                    now() + timedelta(minutes=i.minutes)
                    if i.minutes and c != "Revoke sessions"
                    else None
                ),
                result="Checking",
            )
            stage(u, i, "Action Executed")
            if c == "Revoke sessions":
                require(not signout(t))
                act.restored = now()
            elif c == "Throttle login":
                require(active().filter(scope=c, target=t).exists())
            else:
                after, matched = decision(e.user, e.source, e.resource, p.limit)
                require(matched == act, "An existing control prevents verification")
                result = f"Policy check • {before} → {after}" + (
                    f" at {p.limit}/min" if c == "Rate limit" else ""
                )
            act.result = result
            act.save()
            stage(u, i, "Verified")
    except ValidationError as err:
        stage(u, i, "Action Failed")
        audit(u, str(err.detail[0]), i)
