# residents/views.py
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status
from . import client


class ResidentSearchView(APIView):
    """
    GET /api/residents/search/?q=Juan&barangay=Barangay%20123
    Frontend calls this. Django calls external Residents API.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        q = request.query_params.get("q")
        barangay = request.query_params.get("barangay")

        if not q:
            return Response(
                {"detail": "Query parameter 'q' is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            data = client.search_residents(q, barangay)
        except Exception as e:
            return Response(
                {"detail": f"Error contacting residents API: {e}"},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        return Response(data)


class ResidentDetailProxyView(APIView):
    """
    GET /api/residents/<resident_id>/
    Returns resident detail from external API.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, resident_id):
        try:
            data = client.get_resident(resident_id)
        except Exception as e:
            return Response(
                {"detail": f"Error contacting residents API: {e}"},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        return Response(data)