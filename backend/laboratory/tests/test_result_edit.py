"""
Editing an entered result.

A result is changed through Edit with a reason. The old value and the reason
are kept, the result is marked edited (an "E" on screen, not on the printout),
and its approval is withdrawn so nobody else sees the new value until it is
approved again. An approved result can't be changed quietly by a plain update.
"""
import json

import pytest
from django.test import RequestFactory

from laboratory import views as lab_views
from laboratory.models import LabResultEdit, LabTestRequestPanel
from laboratory.tests.test_walk_in import (  # noqa: F401  (fixtures)
    WALK_IN_URL, blood, cash_mode, creatinine, lab_client, lab_tech, new_patient_payload, renal, urea)


@pytest.fixture(autouse=True)
def lab_stock(db):
    from inventory.models import Department

    return Department.objects.create(name='Lab', is_stock_location=True)


@pytest.fixture
def bench_tech(lab_tech):
    lab_tech.role = lab_tech.LAB_TECH
    lab_tech.is_staff = True
    lab_tech.save()
    return lab_tech


@pytest.fixture
def approved_run(lab_client, bench_tech, cash_mode, urea):
    response = lab_client.post(WALK_IN_URL, {
        'new_patient': new_patient_payload(), 'panels': [urea.id]}, format='json')
    assert response.status_code == 201, response.data
    run = LabTestRequestPanel.objects.get(test_panel=urea)
    run.result = '5.1'
    run.save()
    response = lab_client.patch(f'/lab/lab-test-requests-panel/{run.id}/',
                                {'result_approved': True}, format='json')
    assert response.status_code == 200, response.data
    run.refresh_from_db()
    assert run.result_approved and run.approved_by == bench_tech
    return run


def edit(client, run, **data):
    return client.post(f'/lab/lab-test-requests-panel/{run.id}/edit-result/', data, format='json')


@pytest.mark.django_db
def test_edit_keeps_the_old_value_and_reason_and_withdraws_approval(lab_client, bench_tech, approved_run):
    response = edit(lab_client, approved_run, result='6.4', reason='Transcription error')

    assert response.status_code == 200, response.data
    assert response.data['result'] == '6.4'
    assert response.data['is_edited'] is True
    assert response.data['result_approved'] is False
    assert response.data['last_edit']['reason'] == 'Transcription error'
    assert response.data['last_edit']['previous_result'] == '5.1'

    approved_run.refresh_from_db()
    assert approved_run.approved_by is None
    record = LabResultEdit.objects.get(panel=approved_run)
    assert (record.previous_result, record.new_result, record.edited_by) == ('5.1', '6.4', bench_tech)


@pytest.mark.django_db
def test_edited_result_can_be_approved_again_and_stays_marked(lab_client, bench_tech, approved_run):
    edit(lab_client, approved_run, result='6.4', reason='Transcription error')

    response = lab_client.patch(f'/lab/lab-test-requests-panel/{approved_run.id}/',
                                {'result_approved': True}, format='json')

    assert response.status_code == 200, response.data
    assert response.data['result_approved'] is True
    assert response.data['is_edited'] is True
    approved_run.refresh_from_db()
    assert approved_run.approved_by == bench_tech


@pytest.mark.django_db
@pytest.mark.parametrize('data', [
    {'result': '6.4'},
    {'result': '6.4', 'reason': '   '},
    {'result': '5.1', 'reason': 'No change'},
    {'reason': 'No value'},
])
def test_edit_needs_a_reason_and_a_different_value(lab_client, approved_run, data):
    response = edit(lab_client, approved_run, **data)

    assert response.status_code == 400
    approved_run.refresh_from_db()
    assert approved_run.result == '5.1' and approved_run.result_approved
    assert not LabResultEdit.objects.exists()


@pytest.mark.django_db
def test_approved_result_cannot_be_changed_without_edit(lab_client, approved_run):
    response = lab_client.patch(f'/lab/lab-test-requests-panel/{approved_run.id}/',
                                {'result': '9.9'}, format='json')

    assert response.status_code == 400
    approved_run.refresh_from_db()
    assert approved_run.result == '5.1' and not approved_run.is_edited


@pytest.mark.django_db
def test_is_edited_cannot_be_set_directly(lab_client, approved_run):
    lab_client.patch(f'/lab/lab-test-requests-panel/{approved_run.id}/',
                     {'is_edited': True}, format='json')

    approved_run.refresh_from_db()
    assert not approved_run.is_edited


# ---------------------------------------------------------------------------
# The printout carries approved results only.
# ---------------------------------------------------------------------------

def printed_html(visit_process_id, monkeypatch):
    rendered = {}

    class CapturingHTML:
        def __init__(self, string):
            rendered['html'] = string

        def write_pdf(self):
            return b'%PDF'

    monkeypatch.setattr(lab_views, 'HTML', CapturingHTML)
    lab_views.render_labtestresult_pdf(RequestFactory().get('/'), visit_process_id)
    return rendered['html']


@pytest.fixture
def urea_and_creatinine(lab_client, bench_tech, cash_mode, urea, creatinine, company):
    response = lab_client.post(WALK_IN_URL, {
        'new_patient': new_patient_payload(), 'panels': [urea.id, creatinine.id]}, format='json')
    assert response.status_code == 201, response.data
    runs = {run.test_panel.name: run for run in LabTestRequestPanel.objects.all()}
    runs['Urea'].result = '5.1'
    runs['Urea'].save()
    runs['Creatinine'].result = '987.6'
    runs['Creatinine'].save()
    return runs


def approve(client, run):
    response = client.patch(f'/lab/lab-test-requests-panel/{run.id}/', {'result_approved': True},
                            format='json')
    assert response.status_code == 200, response.data


@pytest.mark.django_db
def test_only_approved_results_print(lab_client, urea_and_creatinine, monkeypatch):
    approve(lab_client, urea_and_creatinine['Urea'])

    html = printed_html(urea_and_creatinine['Urea'].lab_test_request.process_id, monkeypatch)

    assert '5.1' in html
    assert 'Creatinine' not in html and '987.6' not in html


@pytest.mark.django_db
def test_an_edited_result_stays_off_the_printout_until_approved_again(
        lab_client, urea_and_creatinine, monkeypatch):
    urea, creatinine = urea_and_creatinine['Urea'], urea_and_creatinine['Creatinine']
    approve(lab_client, urea)
    approve(lab_client, creatinine)
    process_id = urea.lab_test_request.process_id

    edit(lab_client, creatinine, result='98.7', reason='Wrong dilution')
    html = printed_html(process_id, monkeypatch)
    assert 'Creatinine' not in html and '98.7' not in html

    approve(lab_client, creatinine)
    html = printed_html(process_id, monkeypatch)
    assert '98.7' in html
    # The "E" is for the screen only.
    assert 'is_edited' not in html and '>E<' not in html


@pytest.mark.django_db
def test_nothing_approved_means_no_printout(lab_client, urea_and_creatinine):
    process_id = urea_and_creatinine['Urea'].lab_test_request.process_id

    with pytest.raises(lab_views.NoApprovedResults):
        lab_views.render_labtestresult_pdf(RequestFactory().get('/'), process_id)

    response = lab_views.download_labtestresult_pdf(RequestFactory().get('/'), process_id)
    assert response.status_code == 400
    assert json.loads(response.content) == {'detail': 'No approved results to print yet.'}
