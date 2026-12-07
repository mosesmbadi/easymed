"""
Recording a payment against invoices -- the cashier's screen, an insurer or
employer settling, or an M-Pesa confirmation arriving on its own -- and
applying money already received to invoices later.

The cashier and the M-Pesa callback both go through allocate_payment, so money
is booked the same way however it arrives.
"""
from decimal import Decimal

from django.db import transaction
from django.db.models import Sum

from .adjustments import refresh_invoice_status
from .models import Invoice, InvoiceItem, PaymentAllocation, PaymentReceipt, SubAccount

ZERO = Decimal('0')


class PaymentAllocationError(Exception):
    """The payment can't be recorded as given; the message says why."""


def _payer_invoices(invoice_ids, patient_id=None, insurance_id=None):
    """The selected invoices that this payer has something on."""
    if patient_id:
        return Invoice.objects.filter(id__in=invoice_ids, patient_id=patient_id)
    if insurance_id:
        return Invoice.objects.filter(
            id__in=invoice_ids, invoice_items__payment_mode__insurance_id=insurance_id,
        ).distinct()
    raise PaymentAllocationError("Either patient_id or insurance_id must be provided.")


def _allocate(receipt, invoices, amount):
    """
    Put up to `amount` of `receipt` on the invoices' lines, oldest line first,
    and bring the invoices' statuses up to date. Returns what was placed.

    For each line the payer's outstanding share is read off the line itself:
    `actual_total` is what an insurer owes on its lines, `patient_amount` is the
    patient's own share (the whole line when it is cash, the co-pay when it is
    insured). Less what that payer has already paid on the line.
    """
    insurance_id = receipt.insurance_id
    items = InvoiceItem.objects.filter(invoice__in=invoices)
    if insurance_id:
        items = items.filter(payment_mode__insurance_id=insurance_id)

    remaining = amount
    per_invoice = {}
    for line in items.order_by('item_created_at', 'id'):
        if remaining <= 0:
            break
        if insurance_id:
            due = line.actual_total or ZERO
            paid = line.allocations.filter(receipt__insurance_id=insurance_id)
        else:
            due = line.patient_amount or ZERO
            paid = line.allocations.filter(
                receipt__patient_id=receipt.patient_id, receipt__insurance__isnull=True)
        outstanding = due - (paid.aggregate(total=Sum('amount_applied'))['total'] or ZERO)
        if outstanding <= 0:
            continue
        applied = min(remaining, outstanding)
        PaymentAllocation.objects.create(receipt=receipt, invoice_item=line, amount_applied=applied)
        remaining -= applied
        per_invoice[line.invoice_id] = per_invoice.get(line.invoice_id, ZERO) + applied

    for invoice in invoices:
        applied = per_invoice.get(invoice.id, ZERO)
        if applied and not insurance_id:
            invoice.cash_paid = (invoice.cash_paid or ZERO) + applied
            invoice.save(update_fields=['cash_paid', 'invoice_updated_at'])
        refresh_invoice_status(invoice)

    return amount - remaining


def allocate_payment(*, invoice_ids, sub_account, amount, reference_number,
                     patient_id=None, insurance_id=None, payment_date=None):
    """
    Receipt a payment and put it on the selected invoices, oldest line first.
    `sub_account` is the id of the account the money landed in.

    Money is never turned away for being more than the selected invoices owe:
    it has been received, so it is receipted in full. Whatever can't be placed
    stays on the receipt as the customer's unallocated credit
    (`receipt.unallocated_amount`), shown separately until it is applied to an
    invoice with apply_receipt_credit or refunded.
    """
    try:
        sub_account = SubAccount.objects.select_related('payment_mode').get(id=sub_account)
    except SubAccount.DoesNotExist:
        raise PaymentAllocationError("Invalid sub account.")
    if not sub_account.payment_mode:
        raise PaymentAllocationError("Selected sub account has no linked payment mode.")

    amount = Decimal(str(amount))
    if amount <= 0:
        raise PaymentAllocationError("Enter an amount above zero.")

    invoices = _payer_invoices(invoice_ids, patient_id, insurance_id)
    if not invoices.exists():
        raise PaymentAllocationError("No invoices found for the selected customer/invoice selection.")

    with transaction.atomic():
        receipt = PaymentReceipt.objects.create(
            patient_id=patient_id,
            insurance_id=insurance_id,
            sub_account=sub_account,
            total_amount=amount,
            reference_number=reference_number,
            payment_date=payment_date,
        )
        _allocate(receipt, invoices, amount)

    return receipt


def apply_receipt_credit(*, receipt_id, invoice_ids):
    """
    Put a receipt's unallocated credit on the payer's invoices. Returns the
    receipt; raises PaymentAllocationError if none of it could be placed.
    """
    with transaction.atomic():
        try:
            receipt = PaymentReceipt.objects.select_for_update().get(pk=receipt_id)
        except PaymentReceipt.DoesNotExist:
            raise PaymentAllocationError("No such receipt.")
        available = receipt.unallocated_amount
        if available <= 0:
            raise PaymentAllocationError(f"Receipt #{receipt.id} has no unallocated credit left.")

        invoices = _payer_invoices(invoice_ids, receipt.patient_id, receipt.insurance_id)
        if not invoices.exists():
            raise PaymentAllocationError("None of the selected invoices belong to this receipt's payer.")

        if _allocate(receipt, invoices, available) <= 0:
            payer = "the insurer" if receipt.insurance_id else "the patient"
            raise PaymentAllocationError(f"Nothing on the selected invoices is owed by {payer}.")

    return receipt


def patient_outstanding(invoice):
    """What the patient still owes on this invoice: their share of billed lines, less what they paid."""
    due = invoice.invoice_items.filter(status='billed').aggregate(
        total=Sum('patient_amount'))['total'] or ZERO
    paid = PaymentAllocation.objects.filter(
        invoice_item__invoice=invoice, receipt__patient_id=invoice.patient_id,
        receipt__insurance__isnull=True,
    ).aggregate(total=Sum('amount_applied'))['total'] or ZERO
    return max(ZERO, due - paid)
