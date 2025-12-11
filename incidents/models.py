# incidents/models.py
from django.db import models
from django.conf import settings

User = settings.AUTH_USER_MODEL


class Incident(models.Model):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        REPORTED = "REPORTED", "Reported"
        DISPATCHED = "DISPATCHED", "Dispatched"
        EN_ROUTE = "EN_ROUTE", "Responder En Route"
        ON_SCENE = "ON_SCENE", "On Scene"
        COMPLETED = "COMPLETED", "Completed"
        CANCELLED = "CANCELLED", "Cancelled"

    class Type(models.TextChoices):
        MEDICAL = "MEDICAL", "Medical"
        FIRE = "FIRE", "Fire"
        CRIME = "CRIME", "Crime"
        ACCIDENT = "ACCIDENT", "Accident"
        OTHER = "OTHER", "Other"

    class Severity(models.TextChoices):
        EMERGENCY = "EMERGENCY", "Emergency"
        NON_EMERGENCY = "NON_EMERGENCY", "Non-emergency"

    class ReporterType(models.TextChoices):
        RESIDENT = "RESIDENT", "Resident in barangay"
        NON_RESIDENT = "NON_RESIDENT", "Non-resident / visitor"
        ANONYMOUS = "ANONYMOUS", "Anonymous / unknown"

    class Source(models.TextChoices):
        SELF_REPORT = "SELF_REPORT", "Self-report (logged-in resident)"
        SELF_REPORT_GUEST = "SELF_REPORT_GUEST", "Self-report (guest)"
        BYSTANDER_QR = "BYSTANDER_QR", "Bystander (QR)"
        BYSTANDER_NO_ID = "BYSTANDER_NO_ID", "Bystander (no ID)"

    type = models.CharField(max_length=50, choices=Type.choices)
    severity = models.CharField(
        max_length=20,
        choices=Severity.choices,
        default=Severity.EMERGENCY,
    )
    description = models.TextField(blank=True)

    reported_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name="reported_incidents",
    )

    reporter_type = models.CharField(
        max_length=20,
        choices=ReporterType.choices,
        default=ReporterType.RESIDENT,
    )
    is_reporter_the_patient = models.BooleanField(
        default=True,
        help_text="True if the reporter is the person needing help.",
    )

    # Where did this report come from? (used for flows & analytics)
    source = models.CharField(
        max_length=32,
        choices=Source.choices,
        default=Source.SELF_REPORT,
    )

    # For guests / bystanders (and call-back, anti-prank)
    reporter_phone = models.CharField(
        max_length=50,
        blank=True,
        help_text="Phone number of the reporter, if provided.",
    )

    # For unknown victims or manual descriptions when not linked to a resident
    victim_name = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        help_text="Free-text label if victim is not linked to a resident.",
    )

    # Basic anti-prank / abuse tracking (v1)
    device_id = models.CharField(
        max_length=255,
        blank=True,
        help_text="Client device identifier if available.",
    )
    reporter_ip = models.GenericIPAddressField(
        null=True,
        blank=True,
        help_text="IP address at time of report (for abuse detection).",
    )

    reporter_identity = models.ForeignKey(
        "incidents.ReporterIdentity",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="incidents",
        help_text="Aggregated reporter identity for anti-prank logic.",
    )

    # 🔹 External Residents API reference
    resident_external_id = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        help_text="ID of the resident in the external Residents API.",
    )

    # Snapshot of info resolved from external Residents API (optional)
    resolved_resident_name = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        help_text="Name resolved from external Residents API at report time.",
    )
    resolved_resident_barangay = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        help_text="Barangay name resolved from external Residents API.",
    )
    resolved_resident_phone = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        help_text="Phone from external Residents API.",
    )

    # Generic snapshot fields currently used by serializers / UI
    resident_name = models.CharField(max_length=255, blank=True, null=True)
    resident_contact = models.CharField(max_length=50, blank=True, null=True)

    latitude = models.FloatField()
    longitude = models.FloatField()
    address = models.CharField(max_length=255, blank=True, null=True)

    status = models.CharField(
        max_length=32,
        choices=Status.choices,
        default=Status.REPORTED,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.type} #{self.pk} - {self.status}"

class IncidentAttachment(models.Model):
    """
    Photo/video or other file attached to an incident.
    """
    incident = models.ForeignKey(
        Incident,
        on_delete=models.CASCADE,
        related_name="attachments",
    )
    uploaded_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name="incident_attachments",
    )

    file = models.FileField(upload_to="incident_attachments/")
    caption = models.CharField(max_length=255, blank=True, null=True)

    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Attachment #{self.pk} for Incident #{self.incident_id}"
    
class IncidentFeedback(models.Model):
    incident = models.OneToOneField(
        "incidents.Incident",
        on_delete=models.CASCADE,
        related_name="feedback",
    )
    barangay_official = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="submitted_feedbacks",
    )
    rating = models.PositiveSmallIntegerField()  # 1–5
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Feedback for incident #{self.incident_id} ({self.rating}/5)"

class ReporterIdentity(models.Model):
    """Groups reports by device/phone for basic anti-prank tracking."""

    device_id = models.CharField(
        max_length=255,
        blank=True,
        db_index=True,
        help_text="Client device identifier, if available.",
    )
    reporter_phone = models.CharField(
        max_length=50,
        blank=True,
        db_index=True,
        help_text="Phone number used when reporting incidents.",
    )
    reporter_ip = models.GenericIPAddressField(
        null=True,
        blank=True,
        help_text="Last seen IP for this reporter identity.",
    )

    incidents_count = models.PositiveIntegerField(
        default=0,
        help_text="How many incidents this identity has reported.",
    )
    prank_count = models.PositiveIntegerField(
        default=0,
        help_text="How many incidents were marked as prank / false.",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "Reporter identities"

    def __str__(self) -> str:
        parts = []
        if self.device_id:
            parts.append(self.device_id)
        if self.reporter_phone:
            parts.append(self.reporter_phone)
        return " / ".join(parts) or f"ReporterIdentity {self.pk}"

    @property
    def abuse_score(self) -> int:
        """Simple derived score, can be made more complex later."""
        return self.prank_count