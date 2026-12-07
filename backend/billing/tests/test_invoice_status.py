"""
An invoice is paid when, and only when, receipts cover it, and partly paid in
between. Nobody can mark it paid by hand. Money the invoices don't owe is kept
as the customer's credit, shown, and can be applied later.
"""
from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from billing.models import (
    Invoice, InvoiceItem, MainAccount, PaymentMode, SubAccount,
)
from billing.payments import PaymentAllocationError, allocate_payment, apply_receipt_credit
from company.models import InsuranceCompany
from inventory.models import Department, InsuranceItemSalePrice, Item
from inventory.services import stock as stock_service


@pytest.fixture(autouse=True)
def stock_location(db):
    return Department.objects.get_or_create(name='Main', defaults={'is_stock_location': True})[0]


@pytest.fixture
def cash_mode(db):
    return PaymentMode.objects.create(payment_mode='Cash', payment_category='cash', is_default=True)


@pytest.fixture
def insurer(db):
    return InsuranceCompany.objects.create(name='AAR')


@pytest.fixture
def insurance_mode(insurer):
    return PaymentMode.objects.create(payment_mode='AAR', payment_category='insurance', insurance=insurer)


@pytest.fixture
def till(cash_mode):
    main = MainAccount.objects.create(name='Cash')
    return SubAccount.objects.create(main_account=main, payment_mode=cash_mode, name='Till')


@pytest.fixture
def service(db):
    item = Item.objects.create(
        name='Dressing', desc='Dressing', category='General Appointment',
        units_of_measure='unit', item_code='SRV-1')
    stock_service.set_sale_price(item, Decimal('300.00'))
    return item


@pytest.fixture
def invoice(patient, cash_mode):
    return Invoice.objects.create(patient=patient)


@pytest.fixture
def api(admin_user):
    client = APIClient()
    client.force_authenticate(admin_user)
    return client


def bill(invoice, item, mode=None):
    line = InvoiceItem.objects.create(invoice=invoice, item=item, payment_mode=mode)
    line.status = 'billed'
    line.save()
    return line


def patient_pays(invoice, till, amount, **extra):
    return allocate_payment(
        patient_id=invoice.patient_id, invoice_ids=[invoice.id], sub_account=till.id,
        amount=Decimal(amount), reference_number='CASH', **extra)


def status_of(invoice):
    invoice.refresh_from_db()
    return invoice.status


# Paying

def test_an_invoice_nobody_has_paid_is_unpaid(invoice, service):
    bill(invoice, service)

    assert status_of(invoice) == 'pending'


def test_a_part_payment_makes_it_partially_paid(invoice, service, till):
    bill(invoice, service)

    patient_pays(invoice, till, '100.00')

    assert status_of(invoice) == 'partial'


def test_paying_the_rest_closes_it(invoice, service, till):
    bill(invoice, service)
    patient_pays(invoice, till, '100.00')

    patient_pays(invoice, till, '200.00')

    assert status_of(invoice) == 'paid'


def test_a_line_added_after_payment_reopens_it(invoice, service, till):
    bill(invoice, service)
    patient_pays(invoice, till, '300.00')

    bill(invoice, service)

    assert status_of(invoice) == 'partial'


def test_deleting_the_unpaid_line_closes_it(invoice, service, till):
    bill(invoice, service)
    patient_pays(invoice, till, '300.00')
    extra = bill(invoice, service)

    extra.delete()

    assert status_of(invoice) == 'paid'


def test_an_insured_invoice_waits_for_the_insurer(invoice, service, till, insurer, insurance_mode):
    InsuranceItemSalePrice.objects.create(
        item=service, insurance_company=insurer, sale_price=Decimal('300.00'), co_pay=Decimal('50.00'))
    bill(invoice, service, insurance_mode)

    patient_pays(invoice, till, '50.00')
    assert status_of(invoice) == 'partial'

    allocate_payment(insurance_id=insurer.id, invoice_ids=[invoice.id], sub_account=till.id,
                     amount=Decimal('300.00'), reference_number='CLM')
    assert status_of(invoice) == 'paid'


# Unallocated credit

def test_an_overpayment_is_kept_as_credit(invoice, service, till):
    bill(invoice, service)

    receipt = patient_pays(invoice, till, '500.00')

    assert receipt.total_amount == Decimal('500.00')
    assert receipt.allocated_amount == Decimal('300.00')
    assert receipt.unallocated_amount == Decimal('200.00')
    assert status_of(invoice) == 'paid'


def test_cash_against_lines_an_insurer_owes_is_all_credit(invoice, service, till, insurer, insurance_mode):
    """What 270 receipts in prod were: kept, but shown nowhere. Now they show as credit."""
    InsuranceItemSalePrice.objects.create(
        item=service, insurance_company=insurer, sale_price=Decimal('300.00'), co_pay=Decimal('0'))
    bill(invoice, service, insurance_mode)

    receipt = patient_pays(invoice, till, '300.00')

    assert receipt.unallocated_amount == Decimal('300.00')
    assert status_of(invoice) == 'pending'


def test_the_till_is_told_about_the_credit(invoice, service, till, api):
    bill(invoice, service)

    response = api.post('/billing/allocate-payment/', {
        'patient_id': invoice.patient_id, 'invoice_ids': [invoice.id],
        'sub_account': till.id, 'amount': '500.00', 'reference_number': 'CASH',
    }, format='json')

    assert response.status_code == 201
    assert Decimal(str(response.data['unallocated_amount'])) == Decimal('200.00')


def test_receipts_holding_credit_can_be_listed(invoice, service, till, api):
    bill(invoice, service)
    patient_pays(invoice, till, '300.00')
    with_credit = patient_pays(invoice, till, '50.00')

    rows = api.get('/billing/payment-receipts/', {'unallocated': 'true'}).data

    assert [row['id'] for row in rows] == [with_credit.id]


def test_credit_can_be_applied_to_a_later_invoice(invoice, service, till, patient, api):
    bill(invoice, service)
    receipt = patient_pays(invoice, till, '400.00')
    later = Invoice.objects.create(patient=patient)
    bill(later, service)

    response = api.post(f'/billing/payment-receipts/{receipt.id}/apply/',
                        {'invoice_ids': [later.id]}, format='json')

    assert response.status_code == 200, response.data
    assert Decimal(str(response.data['unallocated_amount'])) == 0
    assert status_of(later) == 'partial'


def test_credit_cannot_go_on_an_invoice_the_payer_owes_nothing_on(invoice, service, till, patient):
    bill(invoice, service)
    receipt = patient_pays(invoice, till, '400.00')
    settled = Invoice.objects.create(patient=patient)

    with pytest.raises(PaymentAllocationError):
        apply_receipt_credit(receipt_id=receipt.id, invoice_ids=[settled.id])

    receipt.refresh_from_db()
    assert receipt.unallocated_amount == Decimal('100.00')


def test_the_unpaid_filter_still_lists_part_paid_invoices(invoice, service, till, api):
    """The till fetches 'pending' invoices to take payment on; a part-paid one is still owed."""
    bill(invoice, service)
    patient_pays(invoice, till, '100.00')

    rows = api.get('/billing/invoices/', {'status': 'pending'}).data
    rows = rows['results'] if isinstance(rows, dict) else rows

    assert invoice.id in [row['id'] for row in rows]


# No marking paid by hand

def test_status_cannot_be_set_through_the_api(invoice, service, api):
    bill(invoice, service)

    response = api.patch(f'/billing/invoices/{invoice.id}/', {'status': 'paid'}, format='json')

    assert response.status_code == 200
    assert status_of(invoice) == 'pending'


def test_the_old_receiptless_payment_endpoint_is_gone(invoice, api):
    response = api.post('/billing/invoice-payments/', {
        'invoice': invoice.id, 'payment_amount': '300.00'}, format='json')

    assert response.status_code == 404


def test_the_invoice_list_shows_paid_and_balance(invoice, service, till, api):
    bill(invoice, service)
    patient_pays(invoice, till, '100.00')

    row = api.get(f'/billing/invoices/{invoice.id}/').data

    assert Decimal(str(row['amount_paid'])) == Decimal('100.00')
    assert Decimal(str(row['balance'])) == Decimal('200.00')
    assert Decimal(str(row['patient_balance'])) == Decimal('200.00')


# The status follows every change, not just payments

def test_a_discount_on_the_rest_closes_a_part_paid_invoice(invoice, service, till):
    from billing.adjustments import apply_invoice_discount
    bill(invoice, service)
    patient_pays(invoice, till, '200.00')

    apply_invoice_discount(invoice, Decimal('100.00'))

    assert status_of(invoice) == 'paid'


def test_crediting_the_unpaid_rest_closes_it(invoice, service, till):
    from billing.adjustments import issue_credit_note
    line = bill(invoice, service)
    patient_pays(invoice, till, '200.00')

    issue_credit_note(invoice=invoice, reason='Overcharged',
                      lines=[{'invoice_item': line.pk, 'amount': Decimal('100.00')}])

    assert status_of(invoice) == 'paid'


def test_deleting_a_paid_line_turns_its_money_into_credit(invoice, service, till):
    line = bill(invoice, service)
    receipt = patient_pays(invoice, till, '300.00')

    line.delete()

    receipt.refresh_from_db()
    assert receipt.unallocated_amount == Decimal('300.00')
    assert status_of(invoice) == 'pending'


def test_deleting_a_whole_invoice_works_and_sends_nothing_to_etims(invoice, service, till, settings):
    from billing.models import EtimsSubmission
    settings.ETIMS_ENABLED = True
    bill(invoice, service)
    bill(invoice, service)

    invoice.delete()

    assert not Invoice.objects.filter(pk=invoice.pk).exists()
    assert not EtimsSubmission.objects.exists()


# Insurer credit

def test_an_insurer_overpayment_is_its_credit_and_stays_off_patient_lines(
        invoice, service, till, insurer, insurance_mode, patient):
    InsuranceItemSalePrice.objects.create(
        item=service, insurance_company=insurer, sale_price=Decimal('300.00'), co_pay=Decimal('0'))
    bill(invoice, service, insurance_mode)
    receipt = allocate_payment(insurance_id=insurer.id, invoice_ids=[invoice.id], sub_account=till.id,
                               amount=Decimal('400.00'), reference_number='CLM')
    cash_invoice = Invoice.objects.create(patient=patient)
    bill(cash_invoice, service)

    assert receipt.unallocated_amount == Decimal('100.00')
    with pytest.raises(PaymentAllocationError):
        apply_receipt_credit(receipt_id=receipt.id, invoice_ids=[cash_invoice.id])
    assert status_of(cash_invoice) == 'pending'


def test_a_receipt_with_no_credit_left_cannot_be_applied(invoice, service, till, api):
    bill(invoice, service)
    receipt = patient_pays(invoice, till, '300.00')

    response = api.post(f'/billing/payment-receipts/{receipt.id}/apply/',
                        {'invoice_ids': [invoice.id]}, format='json')

    assert response.status_code == 400
    assert 'no unallocated credit' in response.data['detail']


def test_a_payment_of_nothing_is_refused(invoice, service, till):
    bill(invoice, service)

    with pytest.raises(PaymentAllocationError):
        patient_pays(invoice, till, '0.00')


# What the screens read

def test_the_patient_balance_leaves_out_what_the_insurer_owes(invoice, service, till, insurer, insurance_mode, api):
    InsuranceItemSalePrice.objects.create(
        item=service, insurance_company=insurer, sale_price=Decimal('300.00'), co_pay=Decimal('50.00'))
    bill(invoice, service, insurance_mode)

    row = api.get(f'/billing/invoices/{invoice.id}/').data

    assert Decimal(str(row['patient_balance'])) == Decimal('50.00')
    assert Decimal(str(row['balance'])) == Decimal('350.00')


def test_the_patients_unpaid_list_includes_part_paid_invoices(invoice, service, till, patient, api):
    bill(invoice, service)
    patient_pays(invoice, till, '100.00')
    paid = Invoice.objects.create(patient=patient)
    bill(paid, service)
    patient_pays(paid, till, '300.00')

    rows = api.get(f'/billing/invoices/patient/{patient.id}/', {'status': 'pending'}).data

    assert [row['id'] for row in rows] == [invoice.id]


def test_the_partial_filter_is_exact(invoice, service, till, patient, api):
    bill(invoice, service)
    patient_pays(invoice, till, '100.00')
    unpaid = Invoice.objects.create(patient=patient)
    bill(unpaid, service)

    rows = api.get('/billing/invoices/', {'status': 'partial'}).data

    assert [row['id'] for row in rows] == [invoice.id]


def test_the_payment_mode_breakdown_counts_part_paid_as_outstanding(invoice, service, till, api):
    bill(invoice, service)
    patient_pays(invoice, till, '100.00')

    rows = api.get('/billing/payment-modes-breakdown/').data
    cash = next(row for row in rows if row['payment_category'] == 'cash')

    assert Decimal(str(cash['total_pending'])) == Decimal('300.00')
    assert Decimal(str(cash['total_paid'])) == 0


def test_the_printed_receipt_shows_the_credit_held(invoice, service, till, api, monkeypatch):
    import billing.views
    rendered = []
    real_html = billing.views.HTML

    def capture(string, **kwargs):
        rendered.append(string)
        return real_html(string=string, **kwargs)

    monkeypatch.setattr(billing.views, 'HTML', capture)
    bill(invoice, service)
    receipt = patient_pays(invoice, till, '500.00')

    response = api.get(f'/billing/download_payment_receipt_pdf/{receipt.id}/')

    assert response.status_code == 200
    assert 'Held as credit on account' in rendered[0]
    assert '200.00' in rendered[0]
