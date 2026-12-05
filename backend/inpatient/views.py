import logging
from rest_framework.views import APIView
from django.shortcuts import get_object_or_404
from django.db.models import Prefetch
from django.db import transaction
from django_filters.rest_framework import DjangoFilterBackend
from django.http import HttpResponse
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied
from rest_framework.decorators import action


from authperms.permissions import IsDoctorUser, IsSeniorNurseUser, IsSystemsAdminUser

from .utils import (generate_discharge_summary_pdf)
from .filters import InpatientFilterSearch, WardFilter, PatientAdmissionFilter, WardNurseAssignmentFilter
from .models import (Bed, PatientAdmission, PatientDischarge, Schedule, ScheduledDrug, ScheduledLabTest, Ward, WardNurseAssignment, InPatientTriage)
from .serializers import (BedSerializer, PatientAdmissionSerializer,
                        PatientDischargeSerializer, ScheduledDrugSerializer, ScheduledLabTestSerializer,
                        WardNurseAssignmentSerializer, WardSerializer, InPatientTriageSerializer,
                        ScheduleSerializer)


logger = logging.getLogger(__name__)


class InPatientTriageViewSet(viewsets.ModelViewSet):
    serializer_class = InPatientTriageSerializer
    permission_classes = [IsDoctorUser | IsSeniorNurseUser | IsSystemsAdminUser]

    def get_queryset(self):
        admission_id = self.kwargs.get('admission_pk')
        return InPatientTriage.objects.filter(patient_admission__id=admission_id)

    def perform_create(self, serializer):
        admission_id = self.kwargs.get('admission_pk')
        patient_admission = get_object_or_404(PatientAdmission, id=admission_id)
        serializer.save(patient_admission=patient_admission)


class PatientAdmissionViewSet(viewsets.ModelViewSet):
    queryset = PatientAdmission.objects.all()
    serializer_class = PatientAdmissionSerializer
    permission_classes = [IsDoctorUser]
    filterset_class = PatientAdmissionFilter
    filter_backends = [InpatientFilterSearch, DjangoFilterBackend]
    search_fields = [
        'patient__first_name', 'patient__second_name', 'admission_id',
        'ward__name', 'bed__bed_number', 'admitted_by__first_name', 'admitted_by__last_name',
        'reason_for_admission'
    ]

    

    def get_queryset(self):
        return PatientAdmission.objects.all()

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        bed = serializer.validated_data.get("bed")

        try:
            with transaction.atomic():
                if bed:
                    bed.status = "occupied"
                    bed.save()
                instance = serializer.save(admitted_by=request.user)
                # Admitting moves the visit off the doctor's desk and into
                # the inpatient track.
                process = instance.attendance_process
                if process and process.track != "inpatient":
                    process.track = "inpatient"
                    process.save(update_fields=["track"])
            return Response(self.get_serializer(instance).data, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response(
                {"Cannot admit patient": str(e)}, status=status.HTTP_400_BAD_REQUEST
            )


class WardNurseAssignmentViewSet(viewsets.ModelViewSet):
    queryset = WardNurseAssignment.objects.all()
    serializer_class = WardNurseAssignmentSerializer
    permission_classes = [IsSeniorNurseUser | IsDoctorUser | IsSystemsAdminUser]
    filter_backends = [DjangoFilterBackend]
    filterset_class = WardNurseAssignmentFilter

    def get_queryset(self):
        """
        Filter assignments based on user role:
        - Senior nurses can only see assignments they made
        - Doctors and system admins can see all assignments
        """
        user = self.request.user
        queryset = WardNurseAssignment.objects.all()
        
        if user.role == user.SENIOR_NURSE:
            # Senior nurses can only see assignments they made
            queryset = queryset.filter(assigned_by=user)
        # Doctors and system admins can see all assignments
        
        return queryset

    def create(self, request, *args, **kwargs):
        if not any([perm().has_permission(request, self) for perm in self.permission_classes]):
            return Response(
                {"detail": "Only a senior nurse, doctor, or super admin can assign a nurse to a ward."},
                status=status.HTTP_403_FORBIDDEN
            )
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            self.perform_create(serializer)
            headers = self.get_success_headers(serializer.data)
            return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    def update(self, request, *args, **kwargs):
        if not any([perm().has_permission(request, self) for perm in self.permission_classes]):
            return Response(
                {"detail": "Only a senior nurse, doctor, or super admin can update nurse assignments."},
                status=status.HTTP_403_FORBIDDEN
            )
        instance = self.get_object() 
        serializer = self.get_serializer(instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        try:
            instance.assigned_by = request.user  
            instance.assigned_at = timezone.now()
            instance.save()
            self.perform_update(serializer)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class WardViewSet(viewsets.ModelViewSet):
    queryset = Ward.objects.all()
    serializer_class = WardSerializer

    @action(detail=True, methods=['get'])
    def nurses(self, request, pk=None):
        ward = self.get_object()
        assignments = ward.nurse_assignments.all()
        data = [
            {
                "id": assignment.nurse.id,
                "name": assignment.nurse.get_fullname() if hasattr(assignment.nurse, 'get_fullname') else str(assignment.nurse)
            }
            for assignment in assignments
        ]
        return Response(data)
    filter_backends = [DjangoFilterBackend]
    filterset_class = WardFilter

    def update(self, request, *args, **kwargs):
        instance = self.get_object() 
        serializer = self.get_serializer(instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        try:
            self.perform_update(serializer)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class BedViewSet(viewsets.ModelViewSet):
    serializer_class = BedSerializer

    def get_queryset(self):
        ward_id = self.kwargs.get('ward_pk')
        queryset = Bed.objects.select_related('ward').prefetch_related(
            Prefetch(
                'current_patient',
                queryset=PatientAdmission.objects.filter(discharge__isnull=True).select_related('patient', 'admitted_by')
            )
        )
        if ward_id:
            return queryset.filter(ward_id=ward_id)
        return queryset

    def create(self, request, *args, **kwargs):
        ward = get_object_or_404(Ward, pk=kwargs.get("ward_pk"))
        existing_beds_count = Bed.objects.filter(ward=ward).count()
        if existing_beds_count >= ward.capacity:
            return Response(
                {"error": f"Ward {ward.name} has reached its capacity of {ward.capacity} beds."},
                status=status.HTTP_400_BAD_REQUEST,
                )

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            serializer.save(ward=ward)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response(
                {"Cannot create bed": str(e)}, status=status.HTTP_400_BAD_REQUEST
                )


class PatientDischargeViewset(viewsets.ModelViewSet):
    queryset = PatientDischarge.objects.all()
    serializer_class = PatientDischargeSerializer
    permission_classes = [IsDoctorUser]

    def create(self, request, *args, **kwargs):
        """
        Create a discharge record for a patient admission.
        """
        admission = get_object_or_404(PatientAdmission, pk=kwargs.get("admission_pk"))
        if hasattr(admission, 'discharge'):
            return Response({"error": "Patient is already discharged"},  status=status.HTTP_400_BAD_REQUEST)
        try:
            serializer = self.get_serializer(data=request.data, context={'request': request, 'admission': admission})
            serializer.is_valid(raise_exception=True)
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        except Exception as e:
            logger.error(f"Failed to discharge patient: {str(e)}", exc_info=True)
            return Response({"error": f"Failed to discharge patient: {str(e)}"}, status=status.HTTP_400_BAD_REQUEST)


class DownloadDischargeSummaryView(APIView):
    def get(self, request, admission_id):
        pdf_file, error = generate_discharge_summary_pdf(admission_id, request)
        if error:
            return Response(error, status=404)
        response = HttpResponse(pdf_file, content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename=\"discharge_summary_{admission_id}.pdf\"'
        return response

class ScheduledDrugViewSet(viewsets.ModelViewSet):
    queryset = ScheduledDrug.objects.all()
    serializer_class = ScheduledDrugSerializer
    permission_classes = [IsDoctorUser | IsSeniorNurseUser | IsSystemsAdminUser]

    def get_queryset(self):
        admission_id = self.kwargs.get('admission_pk')
        if admission_id is None:
            return super().get_queryset()

        return ScheduledDrug.objects.select_related('prescribed_drug', 'prescribed_drug__item').filter(
            prescription_schedule__admission__id=admission_id
        )

    def perform_create(self, serializer):
        admission_id = self.kwargs.get('admission_pk')
        if admission_id is None:
            serializer.save()
            return

        admission = get_object_or_404(PatientAdmission, pk=admission_id)
        if admission.schedules is None:
            admission.schedules = Schedule.objects.create()
            admission.save(update_fields=['schedules'])

        serializer.save(prescription_schedule=admission.schedules)

class ScheduledLabTestViewSet(viewsets.ModelViewSet):
    queryset = ScheduledLabTest.objects.all()
    serializer_class = ScheduledLabTestSerializer
    permission_classes = [IsDoctorUser | IsSeniorNurseUser | IsSystemsAdminUser]

    def get_queryset(self):
        admission_id = self.kwargs.get('admission_pk')
        if admission_id is None:
            return super().get_queryset()

        return ScheduledLabTest.objects.select_related(
            'schedule',
            'lab_test_profile',
            'lab_test_request',
            'lab_test_request__test_profile',
        ).filter(
            schedule__admission__id=admission_id
        )

    def perform_create(self, serializer):
        admission_id = self.kwargs.get('admission_pk')
        if admission_id is None:
            # Non-nested usage; fallback to default behavior.
            serializer.save()
            return

        admission = get_object_or_404(PatientAdmission, pk=admission_id)

        # Backfill schedules for older admissions if needed.
        if admission.schedules is None:
            admission.schedules = Schedule.objects.create()
            admission.save(update_fields=['schedules'])

        # If client passed a LabTestRequest, use it.
        lab_test_request = serializer.validated_data.get('lab_test_request')
        lab_test_profile = serializer.validated_data.get('lab_test_profile')

        if lab_test_request is not None:
            # Backfill profile for legacy consumers
            if lab_test_profile is None and getattr(lab_test_request, 'test_profile', None):
                lab_test_profile = lab_test_request.test_profile
            serializer.save(schedule=admission.schedules, lab_test_profile=lab_test_profile)
            return

        # Otherwise, if client only passed a profile, create the canonical LabTestRequest
        if lab_test_profile is not None:
            from django.db import transaction
            from laboratory.models import LabTestRequest

            attendance_process = admission.attendance_process
            process_test_req = getattr(attendance_process, 'process_test_req', None) if attendance_process else None

            with transaction.atomic():
                lab_req = LabTestRequest.objects.create(
                    process=process_test_req,
                    test_profile=lab_test_profile,
                    note=serializer.validated_data.get('note'),
                    requested_by=self.request.user,
                )
                serializer.save(
                    schedule=admission.schedules,
                    lab_test_request=lab_req,
                    lab_test_profile=lab_test_profile,
                )
            return

        # Neither lab_test_request nor lab_test_profile provided
        from rest_framework import serializers as drf_serializers
        raise drf_serializers.ValidationError({
            'lab_test_request': ['This field is required when lab_test_profile is not provided.'],
            'lab_test_profile': ['This field is required when lab_test_request is not provided.'],
        })
    
class ScheduleViewSet(viewsets.ModelViewSet):
    queryset = Schedule.objects.all()
    serializer_class = ScheduleSerializer
    permission_classes = [IsDoctorUser | IsSeniorNurseUser | IsSystemsAdminUser]
    
    def get_queryset(self):
        admission_id = self.kwargs.get('admission_pk')
        return Schedule.objects.filter(admission__id=admission_id)