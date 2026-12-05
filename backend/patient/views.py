import os
from datetime import datetime
from easymed.pdf import HTML
from django.http import HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404
from django.conf import settings
from django.template.loader import render_to_string
from django.db.models import Count, Exists, IntegerField, OuterRef, Prefetch, Subquery
from django.db.models.functions import Coalesce
from rest_framework import viewsets, status
from rest_framework.pagination import PageNumberPagination
from rest_framework.request import Request
from rest_framework.views import APIView
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters
from drf_spectacular.utils import (extend_schema)


from rest_framework.permissions import SAFE_METHODS, BasePermission
from authperms.permissions import (
    IsDoctorUser, IsLabTechUser, IsNurseUser, IsReceptionistUser,
)
from utils.purge import ForceDeleteMixin, purge_patient
from laboratory.models import LabTestRequest
from company.models import Company
from customuser.models import CustomUser
from .models import (
    ContactDetails,
    Patient,
    NextOfKin,
    Prescription,
    PrescribedDrug,
    PublicAppointment,
    Consultation,
    Referral,
    Triage,
    AttendanceProcess,
    TriageSettings
)
from .serializers import (
    ContactDetailsSerializer,
    PatientSerializer,
    NextOfKinSerializer,
    PrescriptionSerializer,
    PrescribedDrugSerializer,
    PublicAppointmentSerializer,
    ConsultationSerializer,
    ReferralSerializer,
    TriageSerializer,
    AttendanceProcessSerializer,
    TriageSettingsSerializer,
)
from .filters import (
    AttendanceProcessFilter,
    AttendanceProcessTrackFilter,
    PatientFilter,
    ConsultationFilter,
    PatientFilterSearch,
    TriageFilter,
    PrescriptionFilter,
    PrescribedDrugFilter
)


class ConsultationViewSet(viewsets.ModelViewSet):
    queryset = Consultation.objects.all()
    serializer_class = ConsultationSerializer
    filter_backends = (DjangoFilterBackend,)
    filterset_class = ConsultationFilter
    

class ContactDetailsViewSet(viewsets.ModelViewSet):
    queryset = ContactDetails.objects.all()
    serializer_class = ContactDetailsSerializer


class IsReadOnlyRequest(BasePermission):
    def has_permission(self, request, view):
        return request.method in SAFE_METHODS


class PatientViewSet(ForceDeleteMixin, viewsets.ModelViewSet):
    queryset = (Patient.objects.select_related('referred_from')
                .prefetch_related('insurances').order_by('-id'))
    serializer_class = PatientSerializer
    filterset_class = PatientFilter
    # Receptionists (and admins) manage patients; clinical staff (lab, doctors,
    # nurses) only need to read them, e.g. the lab sample-collection modal.
    permission_classes = (
        IsReceptionistUser
        | (IsReadOnlyRequest & (IsDoctorUser | IsNurseUser | IsLabTechUser)),
    )
    filter_backends = [PatientFilterSearch, DjangoFilterBackend]
    search_fields = [
        'unique_id', 'first_name', 'email', 'phone',
        'second_name', 'external_id', 'insurances__name', 'next_of_kin__first_name', 'next_of_kin__second_name',
        'next_of_kin__contacts__tel_no', 'next_of_kin__contacts__email_address',
    ]

    def purge(self, instance, user):
        purge_patient(instance, user)



class PatientByUserIdAPIView(APIView):
    def get_object(self, user_id: int):
        try:
            return CustomUser.objects.get(id=user_id)
        except CustomUser.DoesNotExist:
            return None

    @extend_schema(
        responses=PatientSerializer,
    )
    def get(self, request: Request, user_id: int = None, *args, **kwargs):
        if user_id is None:
            user_id = request.query_params.get('userId')
        
        if user_id is None:
            return Response({"error_message": "User ID is required"}, status=status.HTTP_400_BAD_REQUEST)

        user = self.get_object(user_id)

        if user is None:
            return Response({"error_message": f"user id {user_id} doesn't exist"})

        patient = Patient.objects.filter(user=user)
        if not patient.exists():
            return Response(status=status.HTTP_404_NOT_FOUND)

        serializer = PatientSerializer(patient.first())
        return Response(serializer.data, status=status.HTTP_200_OK)


class PrescribedDrugByPatientIdAPIView(APIView):
    def get_prescribed_drugs_by_patient(self, patient_id: int):
        try:
            patient = get_object_or_404(Patient, id=patient_id)
            attendance_processes = AttendanceProcess.objects.filter(patient=patient)
            prescriptions = Prescription.objects.filter(attendanceprocess__in=attendance_processes)
            prescribed_drugs = PrescribedDrug.objects.filter(prescription__in=prescriptions)
            return prescribed_drugs
        except Patient.DoesNotExist:
            return None

    @extend_schema(
        responses=PrescribedDrugSerializer,
    )
    def get(self, request: Request, patient_id: int, *args, **kwargs):
        prescribed_drugs = self.get_prescribed_drugs_by_patient(patient_id)
        if prescribed_drugs is None:
            return Response({"error_message": f"Patient ID {patient_id} doesn't exist"}, status=status.HTTP_404_NOT_FOUND)
        
        if not prescribed_drugs.exists():
            return Response({"error_message": "No prescribed drugs found for the given patient"}, status=status.HTTP_404_NOT_FOUND)
        
        serializer = PrescribedDrugSerializer(prescribed_drugs, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class PrescribedDrugByPrescriptionViewSet(viewsets.ModelViewSet):
    '''
    Get prescribed drugs by prescription ID
    '''
    queryset = PrescribedDrug.objects.all()
    serializer_class = PrescribedDrugSerializer

    # Override the queryset to filter by prescription_id
    def get_queryset(self):
        prescription_id = self.kwargs.get('prescription_id')
        print(f"Prescription ID: {prescription_id}")
        return PrescribedDrug.objects.filter(prescription__id=prescription_id)


class NextOfKinViewSet(viewsets.ModelViewSet):
    queryset = NextOfKin.objects.all()
    serializer_class = NextOfKinSerializer



class PatientRecordsAPIView(APIView):
    """
    One patient's history of a kind of record, newest first, across every
    visit (outpatient or admitted): `?kind=notes|referrals|prescriptions`.

    The doctor's desk uses it to view past clinical notes, referrals and
    prescriptions grouped by date.
    """
    KINDS = ('notes', 'referrals', 'prescriptions')

    @staticmethod
    def _name(user):
        return user.get_fullname().strip() if user else None

    @staticmethod
    def _admitted(process_ids):
        from inpatient.models import PatientAdmission
        return set(PatientAdmission.objects.filter(
            attendance_process_id__in=process_ids).values_list('attendance_process_id', flat=True))

    def _notes(self, patient):
        notes = (Consultation.objects.filter(patient=patient)
                 .select_related('doctor', 'attendance_process')
                 .order_by('-date_created'))
        admitted = self._admitted([n.attendance_process_id for n in notes if n.attendance_process_id])
        return [{
            'id': n.id,
            'date': n.date_created,
            'track_number': n.attendance_process.track_number if n.attendance_process else None,
            'inpatient': n.attendance_process_id in admitted,
            'doctor': self._name(n.doctor),
            'signs_and_symptoms': n.signs_and_symptoms,
            'diagnosis': n.diagnosis,
            'doctors_note': n.doctors_note,
        } for n in notes]

    def _referrals(self, patient):
        referrals = (Referral.objects.filter(patient=patient)
                     .select_related('referred_by', 'reffered_doctor', 'attendance_process')
                     .order_by('-date_created'))
        admitted = self._admitted([r.attendance_process_id for r in referrals if r.attendance_process_id])
        return [{
            'id': r.id,
            'date': r.date_created,
            'track_number': r.attendance_process.track_number if r.attendance_process else None,
            'inpatient': r.attendance_process_id in admitted,
            'referred_by': self._name(r.referred_by),
            'referred_doctor': self._name(r.reffered_doctor),
            'type': r.get_type_display(),
            'service': r.get_service_display(),
            'preferred_provider': r.preferred_provider,
            'provider_email_contact': r.provider_email_contact,
            'note': r.note,
        } for r in referrals]

    def _prescriptions(self, patient):
        processes = (AttendanceProcess.objects.filter(patient=patient, prescription__isnull=False)
                     .select_related('prescription', 'prescription__created_by', 'doctor')
                     .prefetch_related(Prefetch(
                         'prescription__attendance_prescribed_drugs',
                         queryset=PrescribedDrug.objects.select_related('item').order_by('created_at')))
                     .order_by('-created_at'))
        admitted = self._admitted([p.id for p in processes])
        records = []
        for process in processes:
            drugs = list(process.prescription.attendance_prescribed_drugs.all())
            if not drugs:
                continue
            records.append({
                'id': process.prescription.id,
                'date': drugs[0].created_at,
                'track_number': process.track_number,
                'inpatient': process.id in admitted,
                'prescribed_by': self._name(process.prescription.created_by or process.doctor),
                'drugs': [{
                    'id': d.id,
                    'item_name': d.item.name,
                    'dosage': d.dosage,
                    'frequency': d.frequency,
                    'duration': d.duration,
                    'quantity': d.quantity,
                    'note': d.note,
                    'is_dispensed': d.is_dispensed,
                    'date': d.created_at,
                } for d in drugs],
            })
        records.sort(key=lambda r: r['date'], reverse=True)
        return records

    def get(self, request, patient_id, *args, **kwargs):
        patient = get_object_or_404(Patient, id=patient_id)
        kind = request.query_params.get('kind')
        if kind not in self.KINDS:
            return Response({'error': f"kind must be one of {', '.join(self.KINDS)}"},
                            status=status.HTTP_400_BAD_REQUEST)
        return Response(getattr(self, f'_{kind}')(patient))


class PublicAppointmentViewSet(viewsets.ModelViewSet):
    queryset = PublicAppointment.objects.all()
    serializer_class = PublicAppointmentSerializer


class PrescriptionViewSet(viewsets.ModelViewSet):
    queryset = Prescription.objects.all()
    serializer_class = PrescriptionSerializer
    filter_backends = (DjangoFilterBackend,)
    filterset_class = PrescriptionFilter


class PrescribedDrugViewSet(viewsets.ModelViewSet):
    queryset = PrescribedDrug.objects.all()
    serializer_class = PrescribedDrugSerializer
    filter_backends = (DjangoFilterBackend,)
    filterset_class = PrescribedDrugFilter


class ReferralViewSet(viewsets.ModelViewSet):
    queryset = Referral.objects.all()
    serializer_class = ReferralSerializer


class TriageViewSet(viewsets.ModelViewSet):
    queryset = Triage.objects.all()
    serializer_class = TriageSerializer
    filter_backends = (DjangoFilterBackend,)
    filterset_class = TriageFilter


class AttendanceProcessPagination(PageNumberPagination):
    """
    Visits are read a page at a time. The list used to return every visit the
    facility had ever recorded, each with its invoice lines, on every call from
    about ten screens; as the history grew, the API process grew with it until
    the kernel killed it (2026-11-12/13). `?page_size=` lets a screen ask for
    more, up to the cap.
    """
    page_size = 100
    page_size_query_param = 'page_size'
    max_page_size = 500


def with_attendance_relations(queryset):
    """
    Everything AttendanceProcessSerializer reads, fetched up front, so a page
    of visits costs a fixed handful of queries rather than several per visit.
    """
    from billing.models import InvoiceItem, with_agreed_insurance_price
    from laboratory.models import LabTestRequestPanel

    from laboratory.models import PatientSample

    visit_panels = LabTestRequestPanel.objects.filter(
        lab_test_request__process=OuterRef('process_test_req'))
    approved_results = visit_panels.filter(result_approved=True)
    # A sample still waiting on phlebotomy keeps the visit in that queue.
    uncollected_samples = PatientSample.objects.filter(
        process=OuterRef('process_test_req'), is_sample_collected=False)

    def panel_count(panels):
        counted = (panels.order_by().values('lab_test_request__process')
                   .annotate(n=Count('id')).values('n'))
        return Coalesce(Subquery(counted, output_field=IntegerField()), 0)

    invoice_lines = with_agreed_insurance_price(
        InvoiceItem.objects.select_related('item', 'payment_mode__insurance', 'source_tag'))
    return queryset.select_related(
        'patient__referred_from', 'doctor', 'triage', 'invoice',
        'clinical_note', 'referral',
    ).prefetch_related(
        'patient__insurances',
        Prefetch('invoice__invoice_items', queryset=invoice_lines),
    ).annotate(
        has_approved_lab_results_annotated=Exists(approved_results),
        has_uncollected_samples_annotated=Exists(uncollected_samples),
        lab_panels_total_annotated=panel_count(visit_panels),
        lab_panels_approved_annotated=panel_count(approved_results),
    )


class AttendanceProcessViewSet(viewsets.ModelViewSet):
    queryset = with_attendance_relations(AttendanceProcess.objects.all()).order_by('-id')
    serializer_class = AttendanceProcessSerializer
    pagination_class = AttendanceProcessPagination
    filter_backends = [AttendanceProcessFilter, DjangoFilterBackend]
    filterset_class = AttendanceProcessTrackFilter
    search_fields = [
        'patient__first_name', 'patient__second_name', 'track_number', 'patient_number',
        'doctor__first_name', 'doctor__last_name',
        'lab_tech__first_name', 'lab_tech__last_name',
        'pharmacist__first_name', 'pharmacist__last_name', "reason", 
        "clinical_note__diagnosis", "clinical_note__doctors_note", "clinical_note__signs_and_symptoms",
        "process_test_req__attendace_test_requests__test_profile__name",
        "prescription__attendance_prescribed_drugs__item__name",
    ]
    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

class TriageSettingsView(APIView):
    """
    Get or update the global triage settings.
    Since it's a singleton, there is only one instance.
    """
    def get(self, request, *args, **kwargs):
        settings, _ = TriageSettings.objects.get_or_create(pk=1)
        serializer = TriageSettingsSerializer(settings)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def patch(self, request, *args, **kwargs):
        settings, _ = TriageSettings.objects.get_or_create(pk=1)
        serializer = TriageSettingsSerializer(settings, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# VIEWS FOR REPORTS GENERATION WILL GO HERE
def download_prescription_pdf(request, prescription_id):
    '''
    This view gets the geneated pdf and downloads it locally
    pdf accessed here http://127.0.0.1:8080/patients/reports/download_prescription_pdf/26/
    '''
    prescription = get_object_or_404(Prescription, pk=prescription_id)
    prescribed_drugs = PrescribedDrug.objects.filter(prescription=prescription)
    company = Company.current()
    
    # Get attendance process to get the doctor
    attendance_process = AttendanceProcess.objects.filter(prescription=prescription).first()
    
    # Get signature and logo URLs
    company_logo_url = request.build_absolute_uri(company.logo.url) if company and company.logo else None
    doctor_sig_url = request.build_absolute_uri(attendance_process.doctor.signature.url) if attendance_process and attendance_process.doctor and attendance_process.doctor.signature else None

    # Render the HTML template with the context
    html = render_to_string('prescription.html', {
        'prescription': prescription,
        'prescribed_drugs': prescribed_drugs,
        'company': company,
        'company_logo_url': company_logo_url,
        'doctor_sig_url': doctor_sig_url,
        'attendance_process': attendance_process,
        'patient': attendance_process.patient if attendance_process else None,
        })

    # Use WeasyPrint to generate the PDF from the rendered HTML
    pdf_file = HTML(string=html).write_pdf()

    # Create the HTTP response with the PDF file
    response = HttpResponse(pdf_file, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{prescription.id}.pdf"'
    return response


def generate_lab_tests_report(request):
    '''
    This will give you all lab test requests by a given doctor and date range
    http://127.0.0.1:8080/patients/reports/lab-tests/?doctor_id=1&start_date=2024-08-01&end_date=2024-08-31

    If no date range is specified it will get you a report for all lab test requests
    http://127.0.0.1:8080/patients/reports/lab-tests/?doctor_id=2
    '''
    doctor_id = request.GET.get('doctor_id')
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    company= Company.current()

    if not doctor_id:
        return HttpResponseBadRequest("Missing doctor_id parameter.")
    
    # Handle date range
    if start_date and end_date:
        try:
            start_date = datetime.strptime(start_date, '%Y-%m-%d')
            end_date = datetime.strptime(end_date, '%Y-%m-%d')
            end_date = end_date.replace(hour=23, minute=59, second=59)
        except ValueError:
            return HttpResponseBadRequest("Invalid date format. Please use YYYY-MM-DD.")
    else:
        # If no date range is provided, set start_date and end_date to None
        start_date = None
        end_date = None

    # Get lab test requests by doctor and date range
    if start_date and end_date:
        lab_test_requests = LabTestRequest.objects.filter(
            requested_by_id=doctor_id,
            created_on__range=(start_date.date(), end_date.date())
        ).order_by('created_on')
    else:
        lab_test_requests = LabTestRequest.objects.filter(
            requested_by_id=doctor_id
        ).order_by('created_on')

    if not lab_test_requests.exists():
        return HttpResponse("No lab test requests found for the given doctor.", content_type="text/plain")

    # Render the lab test requests to a template
    html_content = render_to_string('lab_tests_report.html', {'lab_test_requests': lab_test_requests, 'company': company})
    html = HTML(string=html_content)

    try:
        pdf_bytes = html.write_pdf()

        response = HttpResponse(pdf_bytes, content_type='application/pdf')
        response['Content-Disposition'] = f'inline; filename="lab_tests_report_{doctor_id}.pdf"'
        return response
    except Exception as e:
        return HttpResponseBadRequest(f"Error generating PDF: {str(e)}")
