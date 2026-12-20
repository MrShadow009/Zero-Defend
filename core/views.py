import re
from .monitor import monitor, vector
import numpy as np
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User, Group
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as PasswordError
from django.core.cache import cache
from django.conf import settings
from django.views.decorators.csrf import ensure_csrf_cookie, csrf_protect
from django.views.decorators.http import require_POST
from django.http import FileResponse, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404 as get
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied
from .engine import *


@ensure_csrf_cookie
def home(request):
    return FileResponse(
        open(settings.BASE_DIR / "dist/index.html", "rb"), content_type="text/html"
    )


@require_POST
@csrf_protect
def signin(request):
    ip = request.META.get("REMOTE_ADDR", "local")
    if active().filter(scope="Throttle login", target=ip).exists():
        Event.objects.create(
            origin="Authentication",
            source=ip,
            user="—",
            kind="Login",
            resource="Console",
            status="Restricted",
        )
        ping()
        return JsonResponse({"detail": "Login temporarily restricted"}, status=429)
    key = "login:" + request.META.get("REMOTE_ADDR", "local")
    if cache.get(key, 0) >= 12:
        return JsonResponse({"detail": "Please wait one minute"}, status=429)
    u = authenticate(
        request,
        username=request.POST.get("username", ""),
        password=request.POST.get("password", ""),
    )
    if not u or not role(u):
        cache.set(key, cache.get(key, 0) + 1, 60)
        with transaction.atomic():
            p = policy()
            n = (
                Event.objects.filter(
                    origin="Authentication",
                    source=ip,
                    status="Failed",
                    at__gte=now() - timedelta(minutes=1),
                ).count()
                + 1
            )
            e = Event.objects.create(
                origin="Authentication",
                source=ip,
                user="—",
                kind="Login",
                resource="Console",
                status="Failed",
                evidence=f"{n} failed logins in one minute",
            )
            if n >= 5:
                detect(e, p, "Repeated login failures", 64, "Throttle login")
            audit("System", "Console authentication failed")
            ping()
        return JsonResponse({"detail": "Invalid credentials"}, status=403)
    login(request, u)
    audit(u, "Signed in")
    return JsonResponse({"ok": True})


def role(u):
    return (
        u.groups.filter(name__in=["Administrator", "Security Analyst", "Viewer"])
        .values_list("name", flat=True)
        .first()
    )


def allow(v):
    if not v:
        raise PermissionDenied()


def num(n, low=1, high=10**9):
    require(type(n) == int and low <= n <= high, "Number outside allowed range")
    return n


def admin_settings(d, u, p, op):
    if op == "policy":
        cuts = d["cuts"]
        require(
            isinstance(cuts, list)
            and len(cuts) == 3
            and all(num(i, 1, 100) for i in cuts)
            and cuts[0] < cuts[1] < cuts[2]
        )
        p.cuts = cuts
        p.limit = num(d["limit"], 1, 1000)
        p.cpu = num(d["cpu"], 1, 100)
        require(type(d["outbound"]) in (int, float) and 0 < d["outbound"] <= 100000)
        p.outbound = d["outbound"]
        p.save()
        return f"Bands {cuts}, quota {p.limit}"
    if op == "acl":
        r = get(Resource, name=d["file"])
        names = d["names"]
        require(
            isinstance(names, list)
            and all(
                isinstance(s, str) and User.objects.filter(username=s).exists()
                for s in names
            )
        )
        r.authorized = names
        r.save()
        return f"ACL updated for {r.name}: {names}"
    if op == "create":
        require(isinstance(d["password"], str) and len(d["password"]) <= 256)
        require(
            re.fullmatch("[a-zA-Z0-9_.-]{3,32}", d["name"])
            and not User.objects.filter(username=d["name"]).exists(),
            "Invalid or duplicate user",
        )
        g = get(Group, name=d["role"])
        require(g.name in ["Security Analyst", "Administrator", "Viewer"])
        try:
            validate_password(d["password"])
        except PasswordError as ex:
            raise ValidationError(ex.messages)
        new = User.objects.create_user(d["name"], password=d["password"])
        new.groups.add(g)
        return "Created " + new.username + " • " + g.name
    if op == "toggle":
        x = get(User, id=num(d["id"]))
        require(x != u)
        x.is_active = not x.is_active
        x.save()
        if not x.is_active:
            from django.contrib.sessions.models import Session

            for session in Session.objects.filter(expire_date__gt=now()):
                if session.get_decoded().get("_auth_user_id") == str(x.pk):
                    session.delete()
        return f"{x.username} enabled={x.is_active}"
    if op == "purge":
        cutoff = now() - timedelta(days=num(d["days"], 1, 3650))
        n = Event.objects.filter(at__lt=cutoff, incident=None).delete()[0]
        ReviewedSample.objects.filter(at__lt=cutoff).delete()
        Audit.objects.filter(at__lt=cutoff, incident=None).delete()
        return f"Pruned {n} non-incident records"
    raise ValidationError("Unknown command")


def eventrow(e):
    row = dict(
        id=e.pk,
        at=e.at,
        origin=e.origin,
        source=e.source,
        user=e.user,
        resource=e.resource,
        kind=e.kind,
        status=e.status,
        volume=e.volume,
        evidence=e.evidence,
        features=e.features,
    )
    i = getattr(e, "incident", None)
    if i:
        row.update(
            incident=i.pk,
            category=i.category,
            risk=i.risk,
            severity=i.severity,
            state=i.state,
            control=i.control,
            minutes=i.minutes,
            options=options(e),
            target=target(e, i.control),
            confirmed=i.confirmed,
            reason={
                "Host": "Check sustained resource use before taking any action.",
                "Vault": "Review this account and the file access history before restricting downloads.",
                "Authentication": "A temporary login pause can slow repeated attempts. Shared IPs may include legitimate users.",
            }[e.origin],
        )
    return row


@api_view(["GET"])
def state(request):
    u = request.user
    level = role(u)
    allow(level)
    admin = level == "Administrator"
    p = Policy.objects.get(pk=1)
    files = [
        dict(
            name=f.name,
            size=f.size,
            at=f.at,
            authorized=f.authorized if admin else [],
            allowed=u.username in f.authorized,
        )
        for f in Resource.objects.defer("encrypted")
    ]
    q = Event.objects.select_related("incident").order_by("-pk")
    events = [eventrow(e) for e in q[:400]]
    older = [
        eventrow(e)
        for e in q.filter(incident__isnull=False).exclude(
            pk__in=[x["id"] for x in events]
        )[:300]
    ]
    return Response(
        dict(
            username=u.username,
            role=level,
            mode="Enforcement",
            monitor=monitor.snapshot(),
            labels={
                x.observed.isoformat(): x.unusual
                for x in ReviewedSample.objects.order_by("-id")[:2000]
            },
            cpu=p.cpu,
            outbound=p.outbound,
            cuts=p.cuts,
            limit=p.limit,
            events=events,
            older=older,
            controls=controls,
            files=files,
            logs=list(Audit.objects.order_by("-id").values()[:500]),
            actions=list(
                Action.objects.order_by("-id").values(
                    "id",
                    "at",
                    "scope",
                    "target",
                    "result",
                    "expires",
                    "restored",
                    "approval__incident_id",
                    "quota",
                    "approval__operator",
                )[:500]
            ),
            active=list(active().values_list("pk", flat=True)),
            users=(
                [
                    dict(id=x.pk, name=x.username, role=role(x), enabled=x.is_active)
                    for x in User.objects.all()
                ]
                if admin
                else []
            ),
            blocked=q.filter(status="Restricted").count(),
        )
    )


@api_view(["POST"])
@transaction.atomic
def upload(request):
    allow(role(request.user) == "Administrator")
    policy()
    f = request.FILES.get("file")
    require(f and 0 < f.size <= 10 * 1024**2, "Select a file up to 10 MiB")
    require(
        re.fullmatch(r"[\w .()-]{1,120}", f.name)
        and not Resource.objects.filter(name=f.name).exists(),
        "Invalid or duplicate filename",
    )
    Resource.objects.create(
        name=f.name,
        encrypted=cipher().encrypt(f.read()),
        size=f.size,
        authorized=[request.user.username],
    )
    audit(request.user, "Added encrypted file " + f.name)
    ping()
    return Response(dict(message="Encrypted copy stored"))


@api_view(["POST"])
@transaction.atomic
def vault(request):
    allow(role(request.user))
    p = policy()
    require(
        isinstance(request.data, dict) and isinstance(request.data.get("file"), str)
    )
    r = get(Resource, name=request.data["file"])
    user = request.user.username
    ip = request.META.get("REMOTE_ADDR", "local")
    status, act = decision(user, ip, r.name)
    recent = Event.objects.filter(
        origin="Vault", user=user, status=status, at__gt=now() - timedelta(minutes=1)
    )
    n = recent.count() + 1
    e = Event.objects.create(
        origin="Vault",
        source=ip,
        user=user,
        resource=r.name,
        kind="Download",
        status=status,
        volume=r.size if status == "Allowed" else 0,
        evidence=(
            act.scope
            if act
            else f"{n} {status.lower()} requests by {user} in one minute"
        ),
    )
    if status == "Unauthorized" and n >= 3:
        detect(e, p, "Repeated access denials", 58, "Suspend vault access")
    if status == "Allowed" and n >= 8:
        detect(e, p, "Unusual download activity", 70, "Rate limit")
    audit(user, f"{r.name} • {status}")
    ping()
    if status != "Allowed":
        return Response(
            {"detail": status + " • " + e.evidence},
            status=429 if act and act.scope == "Rate limit" else 403,
        )
    return HttpResponse(
        cipher().decrypt(r.encrypted), content_type="application/octet-stream"
    )


def command_body(d, u, admin):
    op = d["op"]
    p = policy()
    if op == "label":
        sample = next(
            (s for s in monitor.snapshot()["samples"] if s["at"] == d["at"]), None
        )
        require(
            sample and sample.get("mse") != None and type(d["unusual"]) == bool,
            "Only scored observations can be labeled.",
        )
        from django.utils.dateparse import parse_datetime

        ReviewedSample.objects.update_or_create(
            observed=parse_datetime(d["at"]),
            defaults=dict(
                at=now(),
                vector=vector(sample),
                operator=u.username,
                unusual=d["unusual"],
            ),
        )
        audit(
            u,
            "Classified host observation " + d["at"] + " unusual=" + str(d["unusual"]),
        )
        return "Label saved"
    if op in [
        "investigate",
        "confirm",
        "submit",
        "modify",
        "approve",
        "reject",
        "resolve",
        "dismiss",
    ]:
        i = get(Incident, id=num(d["id"]))
        e = i.event
        if op == "investigate":
            require(i.state in ["Detected", "Action Failed"])
            stage(u, i, "Under Investigation")
        elif op == "confirm":
            require(i.state == "Under Investigation")
            i.confirmed = True
            i.save()
            audit(u, "Confirmed after review", i)
        elif op == "dismiss":
            require(i.state == "Under Investigation")
            audit(u, "Reviewed without restriction", i)
            stage(u, i, "Resolved")
        elif op == "submit":
            require(i.state == "Under Investigation" and e.origin != "Host")
            stage(u, i, "Awaiting Approval")
        elif op == "modify":
            require(
                i.state in ["Under Investigation", "Awaiting Approval"]
                and d["control"] in options(e)
                and e.origin != "Host"
            )
            i.control = d["control"]
            i.minutes = num(d["minutes"], 0, 43200)
            if i.control == "Throttle login":
                require(1 <= i.minutes <= 15, "Choose 1–15 minutes")
            i.save()
            audit(u, f"Revised to {i.control} for {i.minutes} min", i)
        elif op == "resolve":
            require(i.state == "Verified")
            stage(u, i, "Resolved")
        else:
            require(
                i.state == "Awaiting Approval"
                and i.control == d["control"]
                and i.minutes == d["minutes"]
                and p.limit == d["limit"],
                "Review the current proposal first",
            )
            a = Approval.objects.create(
                operator=u.username,
                incident=i,
                control=i.control,
                minutes=i.minutes,
                decision=op,
            )
            if op == "reject":
                stage(u, i, "Rejected")
            else:
                execute(u, i, p, a)
        return i.state
    if op == "restore":
        a = get(Action, id=num(d["id"]), restored=None)
        a.restored = now()
        a.save()
        audit(u, "Removed " + a.scope, a.approval.incident)
        return "Restriction removed"
    msg = admin_settings(d, u, p, op)
    audit(u, msg)
    return msg


@api_view(["POST"])
def command(request):
    try:
        d = request.data
        require(isinstance(d, dict) and isinstance(d.get("op"), str))
        op = d["op"]
        u = request.user
        level = role(u)
        admin = level == "Administrator"
        if op == "logout":
            audit(u, "Signed out")
            logout(request)
            return Response({"message": "Signed out"})
        allow(
            admin
            or (
                level == "Security Analyst"
                and op in ["investigate", "confirm", "submit", "modify", "dismiss"]
            )
        )
        if op in ("start", "stop"):
            if op == "start":
                monitor.start()
                msg = "Monitoring started"
            else:
                monitor.stop()
                msg = "Monitoring stopped"
            audit(u, msg)
            ping()
        else:
            with transaction.atomic():
                msg = command_body(d, u, admin)
                ping()
        return Response({"message": msg})
    except (KeyError, ValueError, TypeError):
        raise ValidationError("Invalid parameters")
