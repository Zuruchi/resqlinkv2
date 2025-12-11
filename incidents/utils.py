# incidents/utils.py
from accounts.models import User
from dispatching.models import Assignment
from .models import Incident


def user_can_access_incident(user: User, incident: Incident) -> bool:
    """
    Defines who is allowed to view/attach/chat about a given incident.
    """
    # Admin / Dispatcher: full access
    if user.role in [User.Roles.ADMIN, User.Roles.DISPATCHER]:
        return True

    # Barangay official: only incidents from their barangay
    if user.role == User.Roles.BARANGAY_OFFICIAL:
        if user.barangay and incident.reported_by and incident.reported_by.barangay:
            return incident.reported_by.barangay == user.barangay
        return False

    # Responder: only incidents assigned to them
    if user.role == User.Roles.RESPONDER:
        return Assignment.objects.filter(
            incident=incident,
            responder=user,
        ).exists()

    # Everyone else: no access
    return False