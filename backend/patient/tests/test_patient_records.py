"""
A patient's clinical notes, referrals and prescriptions, from every visit,
for the doctor's desk "View ..." actions.
"""
import pytest

from inpatient.models import PatientAdmission
from patient.models import AttendanceProcess, Consultation, PrescribedDrug, Referral


def url(patient, kind):
    return f'/patients/patient-records/{patient.id}/?kind={kind}'


@pytest.mark.django_db
def test_notes_from_every_visit_marked_inpatient_or_not(
        authenticated_doctor_client, doctor, patient, ward, bed):
    outpatient = AttendanceProcess.objects.create(patient=patient, reason='Cough', created_by=doctor)
    inpatient = AttendanceProcess.objects.create(patient=patient, reason='Fever', created_by=doctor)
    PatientAdmission.objects.create(
        patient=patient, ward=ward, bed=bed, reason_for_admission='Fever',
        attendance_process=inpatient, admitted_by=doctor)
    Consultation.objects.create(doctor=doctor, patient=patient, diagnosis='URTI',
                                attendance_process=outpatient)
    Consultation.objects.create(doctor=doctor, patient=patient, diagnosis='Malaria',
                                attendance_process=inpatient)

    response = authenticated_doctor_client.get(url(patient, 'notes'))

    assert response.status_code == 200
    by_diagnosis = {n['diagnosis']: n for n in response.data}
    assert set(by_diagnosis) == {'URTI', 'Malaria'}
    assert by_diagnosis['Malaria']['inpatient'] is True
    assert by_diagnosis['URTI']['inpatient'] is False
    assert by_diagnosis['URTI']['track_number'] == outpatient.track_number


@pytest.mark.django_db
def test_referrals(authenticated_doctor_client, doctor, patient):
    Referral.objects.create(patient=patient, referred_by=doctor, service='dentist', note='Tooth')

    response = authenticated_doctor_client.get(url(patient, 'referrals'))

    assert response.status_code == 200
    assert len(response.data) == 1
    assert response.data[0]['service'] == 'Dentist'
    assert response.data[0]['note'] == 'Tooth'


@pytest.mark.django_db
def test_prescriptions_list_drugs_and_skip_empty_ones(
        authenticated_doctor_client, doctor, patient, item):
    with_drugs = AttendanceProcess.objects.create(patient=patient, reason='Pain', created_by=doctor)
    AttendanceProcess.objects.create(patient=patient, reason='Check-up', created_by=doctor)
    PrescribedDrug.objects.create(prescription=with_drugs.prescription, item=item,
                                  dosage='1', frequency='3x', duration='5 days')

    response = authenticated_doctor_client.get(url(patient, 'prescriptions'))

    assert response.status_code == 200
    assert [p['id'] for p in response.data] == [with_drugs.prescription.id]
    assert response.data[0]['drugs'][0]['item_name'] == item.name


@pytest.mark.django_db
def test_no_records_is_an_empty_list(authenticated_doctor_client, doctor, patient):
    response = authenticated_doctor_client.get(url(patient, 'notes'))
    assert response.status_code == 200
    assert response.data == []


@pytest.mark.django_db
def test_unknown_kind_is_refused(authenticated_doctor_client, patient):
    response = authenticated_doctor_client.get(url(patient, 'invoices'))
    assert response.status_code == 400
