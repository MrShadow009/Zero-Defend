from django.db import models as m
from django.utils.timezone import now


class Record(m.Model):
    at = m.DateTimeField(default=now, db_index=True)

    class Meta:
        abstract = True


class Policy(m.Model):
    cuts = m.JSONField(default=list)
    limit = m.PositiveIntegerField(default=5)
    outbound = m.FloatField(default=10)
    cpu = m.IntegerField(default=95)


class Resource(Record):
    name = m.TextField(unique=True)
    authorized = m.JSONField()
    encrypted = m.BinaryField()
    size = m.PositiveIntegerField()


class Event(Record):
    origin = m.TextField()
    source = m.TextField()
    user = m.TextField()
    resource = m.TextField()
    kind = m.TextField()
    status = m.TextField()
    volume = m.PositiveIntegerField(default=0)
    evidence = m.TextField(default="")
    features = m.JSONField(default=dict)


class Incident(m.Model):
    event = m.OneToOneField(Event, on_delete=m.PROTECT)
    category = m.TextField()
    risk = m.IntegerField()
    severity = m.TextField()
    state = m.TextField(default="Detected")
    control = m.TextField()
    minutes = m.IntegerField(default=30)
    confirmed = m.BooleanField(default=False)


class Approval(Record):
    incident = m.ForeignKey(Incident, on_delete=m.PROTECT)
    operator = m.TextField()
    decision = m.TextField()
    control = m.TextField()
    minutes = m.IntegerField()


class Action(Record):
    approval = m.OneToOneField(Approval, on_delete=m.PROTECT)
    scope = m.TextField()
    target = m.TextField()
    expires = m.DateTimeField(null=True)
    restored = m.DateTimeField(null=True)
    result = m.TextField()
    quota = m.IntegerField()


class Audit(Record):
    operator = m.TextField()
    detail = m.TextField()
    incident = m.ForeignKey(Incident, null=True, on_delete=m.SET_NULL)


class ReviewedSample(Record):
    observed = m.DateTimeField(unique=True)
    vector = m.JSONField()
    unusual = m.BooleanField()
    operator = m.TextField()
