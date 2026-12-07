import datetime as _dt
from django.shortcuts import render, Http404
from rest_framework import viewsets, status
from django.template.loader import get_template

from .models import Invoice, InvoiceItem, PaymentMode, MainAccount, SubAccount
from inventory.models import IncomingItem
from rest_framework import generics
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.template.loader import get_template
from django.conf import settings
from easymed.pdf import HTML
from rest_framework import serializers
from rest_framework.response import Response
from django.db.models import DecimalField, F, ProtectedError, Sum, Q, Value
from django.db.models.functions import Coalesce
from django.db import transaction
from django.utils import timezone
from decimal import Decimal
from rest_framework.decorators import action
from rest_framework.views import APIView
from django_filters.rest_framework import DjangoFilterBackend

from billing.filters import InvoiceFilterSearch, InvoiceFilter, filter_invoice_status
from .models import AccountTransfer, CreditNote, InvoiceItem, Invoice, PaymentReceipt, PaymentAllocation
from .adjustments import AdjustmentError, apply_invoice_discount, issue_credit_note
from .payments import PaymentAllocationError, allocate_payment, apply_receipt_credit
from .transfers import TransferError, make_transfer, reverse_transfer
from company.models import Company
from inventory.models import InsuranceItemSalePrice
from authperms.permissions import (
    IsDoctorUser,
    IsLabTechUser,
    IsNurseUser,
    IsReceptionistUser,
    IsSystemsAdminUser,
)
from .serializers import (
    CreditNoteSerializer, InvoiceDiscountSerializer, IssueCreditNoteSerializer,
    InvoiceItemSerializer, InvoiceSerializer,
    PaymentModeSerializer,
    PaymentReceiptSerializer, AllocatePaymentRequestSerializer, ApplyReceiptCreditSerializer,
    MainAccountSerializer, SubAccountSerializer,
    AccountTransferSerializer, MakeAccountTransferSerializer,
    )


class InvoiceItemsByInsuranceCompany(generics.ListAPIView):
    """
    API View to return all invoice items for a specific insurance company.
    Expected URL format: /billing/invoice-items/insurance-company/?insurance_company_id=5
    """
    serializer_class = InvoiceItemSerializer
    permission_classes = (IsDoctorUser | IsNurseUser | IsLabTechUser | IsReceptionistUser,)

    def get_queryset(self):
        insurance_company_id = self.request.query_params.get('insurance_company_id')
        if not insurance_company_id:
            raise Http404("insurance_company_id parameter is required")
            
        return InvoiceItem.objects.filter(
            payment_mode__insurance_id=insurance_company_id
        ).order_by('-item_created_at')


def with_invoice_relations(queryset):
    """
    Everything InvoiceSerializer reads, fetched up front. Without it a list
    costs several queries per line plus one per invoice, and the till's
    invoice list took over a minute on two months of history.
    """
    return queryset.select_related('patient__referred_from').prefetch_related(
        'invoice_items__item',
        'invoice_items__payment_mode__insurance',
        'invoice_items__source_tag',
        'invoice_items__allocations__receipt',
    )


class InvoiceViewset(viewsets.ModelViewSet):
    queryset = with_invoice_relations(Invoice.objects.all()).order_by('-id')
    serializer_class = InvoiceSerializer
    permission_classes = (
        IsDoctorUser | IsNurseUser | IsLabTechUser | IsReceptionistUser | IsSystemsAdminUser,)
    filter_backends = [InvoiceFilterSearch, DjangoFilterBackend]
    filterset_class = InvoiceFilter
    search_fields = [
        'patient__first_name', 'patient__second_name', 'invoice_number'
    ]

    @action(detail=True, methods=['post'], url_path='discount', permission_classes=[IsSystemsAdminUser])
    def discount(self, request, pk=None):
        """Set the discount on what the patient pays across this invoice. 0 takes it off."""
        serializer = InvoiceDiscountSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            invoice = apply_invoice_discount(self.get_object(), serializer.validated_data['amount'])
        except AdjustmentError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        fresh = with_invoice_relations(Invoice.objects.filter(pk=invoice.pk)).get()
        return Response(InvoiceSerializer(fresh).data)


class CreditNoteViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Credit notes can be read by anyone at the till, issued only by an admin,
    and never changed afterwards. Issue another one to correct one.
    """
    queryset = CreditNote.objects.select_related(
        'invoice__patient', 'issued_by').prefetch_related('lines__invoice_item__item')
    serializer_class = CreditNoteSerializer
    permission_classes = (
        IsDoctorUser | IsNurseUser | IsLabTechUser | IsReceptionistUser | IsSystemsAdminUser,)
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['invoice', 'invoice__patient']

    def get_permissions(self):
        if self.action == 'create':
            return [IsSystemsAdminUser()]
        return super().get_permissions()

    def create(self, request, *args, **kwargs):
        serializer = IssueCreditNoteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            note = issue_credit_note(
                invoice=data['invoice'], reason=data['reason'], lines=data.get('lines'),
                restock=data['restock'], issued_by=request.user)
        except AdjustmentError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(self.get_serializer(note).data, status=status.HTTP_201_CREATED)


def download_credit_note_pdf(request, credit_note_id):
    note = get_object_or_404(
        CreditNote.objects.select_related('invoice__patient', 'issued_by'), pk=credit_note_id)
    company = Company.current()
    company_logo_url = (request.build_absolute_uri(company.logo.url)
                        if company and getattr(company, 'logo', None) else None)
    html = get_template('credit_note.html').render({
        'note': note,
        'lines': note.lines.select_related('invoice_item__item'),
        'company': company,
        'company_logo_url': company_logo_url,
    })
    response = HttpResponse(HTML(string=html).write_pdf(), content_type='application/pdf')
    response['Content-Disposition'] = f'inline; filename="{note.credit_note_number}.pdf"'
    return response


class InvoicesByPatientId(generics.ListAPIView):
    serializer_class = InvoiceSerializer

    def get_queryset(self):
        patient_id = self.kwargs['patient_id']
        queryset = with_invoice_relations(Invoice.objects.filter(patient_id=patient_id))

        status_filter = self.request.query_params.get('status')
        if status_filter:
            queryset = filter_invoice_status(queryset, status_filter)

        return queryset.order_by('-invoice_created_at')


class InvoicesByInsuranceId(APIView):
    permission_classes = (IsDoctorUser | IsNurseUser | IsLabTechUser | IsReceptionistUser,)

    def get(self, request, insurance_id):
        status_filter = request.query_params.get('status')

        invoices = Invoice.objects.filter(
            invoice_items__payment_mode__insurance_id=insurance_id
        ).select_related('patient').prefetch_related(
            'invoice_items__payment_mode'
        ).distinct().order_by('-invoice_created_at')

        result = []
        for inv in invoices:
            insurance_items = inv.invoice_items.filter(payment_mode__insurance_id=insurance_id)

            insurance_total = Decimal('0')
            insurance_paid = Decimal('0')

            for item in insurance_items:
                component_total = item.actual_total or Decimal('0')
                applied = item.allocations.filter(
                    receipt__insurance_id=insurance_id
                ).aggregate(total=Sum('amount_applied'))['total'] or Decimal('0')

                insurance_total += component_total
                insurance_paid += applied

            insurance_balance = insurance_total - insurance_paid
            if insurance_balance < 0:
                insurance_balance = Decimal('0')

            insurance_status = 'paid' if insurance_balance <= 0 else 'pending'
            if status_filter in ('pending', 'paid') and insurance_status != status_filter:
                continue

            result.append({
                'id': inv.id,
                'invoice_number': inv.invoice_number,
                'invoice_date': inv.invoice_date,
                'patient': {
                    'id': inv.patient_id,
                    'first_name': getattr(inv.patient, 'first_name', ''),
                    'second_name': getattr(inv.patient, 'second_name', ''),
                } if inv.patient_id else None,
                # Keep compatibility with existing frontend columns/calculations.
                'invoice_amount': insurance_total,
                'cash_paid': insurance_paid,
                'status': insurance_status,
                # Explicit insurance-specific totals.
                'insurance_total': insurance_total,
                'insurance_paid': insurance_paid,
                'insurance_balance': insurance_balance,
            })

        return Response(result)

class InvoiceItemViewset(viewsets.ModelViewSet):
    queryset = InvoiceItem.objects.all().order_by('-id')
    serializer_class = InvoiceItemSerializer
    permission_classes = (
        IsDoctorUser | IsNurseUser | IsLabTechUser | IsReceptionistUser | IsSystemsAdminUser,)

    def partial_update(self, request, *args, **kwargs):
        try:
            # Get the specific invoice item instance
            instance = self.get_object()

            # Use the serializer with the `partial=True` flag for partial updates
            serializer = self.get_serializer(instance, data=request.data, partial=True)

            if serializer.is_valid():
                # Save the partial update
                serializer.save()
                return Response(serializer.data, status=status.HTTP_200_OK)

            # If the data is invalid, return a 422 error
            return Response(serializer.errors, status=status.HTTP_422_UNPROCESSABLE_ENTITY)

        except serializers.ValidationError as e:
            error_message = str(e.detail['detail']).strip("[] '\"")
            return Response({'error': error_message}, status=status.HTTP_422_UNPROCESSABLE_ENTITY)

class InvoiceItemsByInvoiceId(generics.ListAPIView):
    serializer_class = InvoiceItemSerializer

    def get_queryset(self):
        invoice_id = self.kwargs['invoice_id']
        return InvoiceItem.objects.filter(invoice_id=invoice_id)


class PaymentModeViewset(viewsets.ModelViewSet):
        queryset = PaymentMode.objects.all()
        serializer_class = PaymentModeSerializer


class RefuseDeleteWithTransfersMixin:
    """Transfers are kept for good, so an account that has any can't be deleted."""

    def destroy(self, request, *args, **kwargs):
        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError:
            return Response(
                {'detail': "This account has transfers on record, so it can't be deleted."},
                status=status.HTTP_409_CONFLICT)


class MainAccountViewSet(RefuseDeleteWithTransfersMixin, viewsets.ModelViewSet):
    queryset = MainAccount.objects.all().order_by('-id')
    serializer_class = MainAccountSerializer


class SubAccountViewSet(RefuseDeleteWithTransfersMixin, viewsets.ModelViewSet):
    queryset = SubAccount.objects.all().order_by('-id')
    serializer_class = SubAccountSerializer


class AccountTransferViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Transfers between sub-accounts. Anyone at the till can read them, only an
    admin can make or reverse one, and none can be changed afterwards.
    """
    queryset = AccountTransfer.objects.select_related(
        'from_account', 'to_account', 'reversal_of', 'reversed_by', 'created_by')
    serializer_class = AccountTransferSerializer
    permission_classes = (IsDoctorUser | IsNurseUser | IsLabTechUser | IsReceptionistUser,)
    filter_backends = [DjangoFilterBackend]
    filterset_fields = {
        'from_account': ['exact'],
        'to_account': ['exact'],
        'transfer_date': ['gte', 'lte'],
    }

    def get_permissions(self):
        if self.action == 'create':
            return [IsSystemsAdminUser()]
        return super().get_permissions()

    def create(self, request, *args, **kwargs):
        serializer = MakeAccountTransferSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            transfer = make_transfer(**serializer.validated_data, created_by=request.user)
        except TransferError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(self.get_serializer(transfer).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'], url_path='reverse', permission_classes=[IsSystemsAdminUser])
    def reverse(self, request, pk=None):
        try:
            reversal = reverse_transfer(self.get_object(), created_by=request.user)
        except TransferError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(self.get_serializer(reversal).data, status=status.HTTP_201_CREATED)


class PaymentReceiptViewset(viewsets.ReadOnlyModelViewSet):
    """
    API ViewSet to list and retrieve payment receipts.
    Read-only as receipts should not be edited or deleted.
    """
    queryset = PaymentReceipt.objects.all().select_related(
        'patient', 'insurance', 'payment_mode', 'sub_account__payment_mode', 'sub_account__main_account'
    ).prefetch_related(
        'allocations__invoice_item__invoice'
    ).order_by('-created_at')
    serializer_class = PaymentReceiptSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['patient', 'insurance', 'payment_date']

    def get_queryset(self):
        queryset = super().get_queryset()
        # ?unallocated=true: receipts still holding money that is on no invoice.
        if self.request.query_params.get('unallocated') in ('1', 'true', 'yes'):
            zero = Value(Decimal('0'), output_field=DecimalField(max_digits=12, decimal_places=2))
            queryset = queryset.annotate(
                placed=Coalesce(Sum('allocations__amount_applied'), zero),
            ).filter(total_amount__gt=F('placed'))
        return queryset

    @action(detail=True, methods=['post'], url_path='apply')
    def apply(self, request, pk=None):
        """Put this receipt's unallocated credit on the payer's invoices."""
        serializer = ApplyReceiptCreditSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            apply_receipt_credit(receipt_id=pk, invoice_ids=serializer.validated_data['invoice_ids'])
        except PaymentAllocationError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(PaymentReceiptSerializer(self.get_queryset().get(pk=pk)).data)


class PaymentBreakdownView(APIView):
    """
    API View to return the total payments breakdown per PaymentMode.
    """

    def get(self, request, *args, **kwargs):
        # Aggregate total amounts per payment mode
        payment_modes = PaymentMode.objects.prefetch_related('invoiceitem_set__invoice').all()
        breakdown = []

        for payment_mode in payment_modes:
            # Get all invoice items associated with the current payment mode
            invoice_items = InvoiceItem.objects.filter(payment_mode=payment_mode)

            # Calculate total amounts based on invoice status
            total_paid = invoice_items.filter(invoice__status='paid').aggregate(
                total=Sum('item_amount')
            )['total'] or 0

            total_pending = invoice_items.filter(invoice__status__in=['pending', 'partial']).aggregate(
                total=Sum('item_amount')
            )['total'] or 0

            total_amount = total_paid + total_pending

            # Build response for the current payment mode
            breakdown.append({
                "payment_mode": payment_mode.payment_mode,
                "payment_category": payment_mode.payment_category,
                "total_amount": total_amount,
                "total_paid": total_paid,
                "total_pending": total_pending,
            })

        return Response(breakdown, status=status.HTTP_200_OK)


class AllocatePaymentView(APIView):
    """
    Allocate a single payment amount across the oldest invoice items in the selected invoices.
    Rules:
    - Only applies to the patient's invoices provided.
    - Allocation order: by InvoiceItem.item_created_at ascending.
    - For each InvoiceItem the outstanding component is read off the line
      itself: `actual_total` is what the billed party owes (the insurer on an
      insurance line, the patient on any other) and `patient_amount` is the
      patient's own share, co-pay included. Neither is reconstructed by
      subtraction any more.
    - Minus any previous allocations to that item.
    - Creates a PaymentReceipt and PaymentAllocation entries.
    - Updates Invoice.cash_paid totals accordingly.
    """

    def post(self, request, *args, **kwargs):
        req_ser = AllocatePaymentRequestSerializer(data=request.data)
        req_ser.is_valid(raise_exception=True)
        try:
            # Dated by the server, never by the client: see the request serializer.
            receipt = allocate_payment(**req_ser.validated_data, payment_date=timezone.localdate())
        except PaymentAllocationError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(PaymentReceiptSerializer(receipt).data, status=status.HTTP_201_CREATED)


def download_payment_receipt_pdf(request, receipt_id):
    receipt = get_object_or_404(PaymentReceipt, pk=receipt_id)
    company = Company.current()

    company_logo_url = request.build_absolute_uri(company.logo.url) if company and company.logo else None

    allocations = receipt.allocations.select_related('invoice_item__invoice', 'invoice_item__item').all()
    # Group by invoice for display
    grouped = {}
    for alloc in allocations:
        inv = alloc.invoice_item.invoice
        grouped.setdefault(inv, []).append(alloc)

    invoice_numbers = [inv.invoice_number for inv in grouped.keys() if getattr(inv, 'invoice_number', None)]

    html_template = get_template('payment_receipt.html').render({
        'company_logo_url': company_logo_url,
        'company': company,
        'receipt': receipt,
        'allocations_grouped': grouped,
        'unallocated_amount': receipt.unallocated_amount,
        'invoice_numbers': invoice_numbers,
    })

    pdf_file = HTML(string=html_template).write_pdf()
    response = HttpResponse(pdf_file, content_type='application/pdf')
    response['Content-Disposition'] = f'filename="payment_receipt_{receipt.id}.pdf"'
    return response

def download_invoice_pdf(request, invoice_id):
    '''
    This view gets the generated pdf and downloads it locally
    pdf accessed here http://127.0.0.1:8080/billing/download_invoice_pdf/26/
    '''
    invoice = get_object_or_404(Invoice, pk=invoice_id)
    invoice_items = InvoiceItem.objects.filter(invoice=invoice)
    company = Company.current()
    patient = invoice.patient
    insurance_items = invoice_items.filter(payment_mode__payment_category="insurance")
    insurance_names_str = ", ".join(insurance_items.values_list('payment_mode__payment_mode', flat=True).distinct())

    company_logo_url = request.build_absolute_uri(company.logo.url) if (company and getattr(company, 'logo', None)) else None

    for item in invoice_items:
        regular_sale_price = item.sale_price  
        if not regular_sale_price:
            regular_sale_price = item.item_amount or 0  
        if item.payment_mode and item.payment_mode.payment_category == 'insurance' and item.payment_mode.insurance:
            insurance_price = InsuranceItemSalePrice.objects.filter(
                item=item.item,
                insurance_company=item.payment_mode.insurance
            ).first()
            if insurance_price:
                item.insurance_sale_price = insurance_price.sale_price
                item.co_pay = insurance_price.co_pay
            else:
                item.insurance_sale_price = None
                item.co_pay = None
        else:
            item.insurance_sale_price = None
            item.co_pay = None

        # The line already knows what it is worth in total, quantity included.
        # Adding the insurer price to the co-pay here re-derived that from the
        # current price rows and silently dropped the quantity, so two boxes
        # printed as one.
        item.total_amount = item.item_amount or regular_sale_price

    subtotal = sum(item.total_amount for item in invoice_items)
    discount_total = sum(item.discount + item.invoice_discount for item in invoice_items)
    credited_total = sum(item.credited_amount for item in invoice_items)
    net_total = subtotal - discount_total - credited_total

    # What each side owes now, with the patient's shown before discount so the
    # summary adds up: Cash - Discount + Credit = Total.
    credit_total = sum(item.insurer_amount for item in invoice_items)
    cash_total = net_total - credit_total + discount_total

    # tax = sum((item.item.vat_rate or 0) * item.total_amount / 100 for item in invoice_items)

    paid = PaymentAllocation.objects.filter(invoice_item__invoice=invoice).aggregate(
        total=Sum('amount_applied'))['total'] or 0
    balance = net_total - paid

    html_template = get_template('invoice.html').render({
        'company_logo_url': company_logo_url,
        'invoice': invoice,
        'invoice_items': invoice_items,
        'company': company,
        'subtotal': subtotal,
        'credit_total': credit_total,
        'cash_total': cash_total,
        'discount_total': discount_total,
        'credited_total': credited_total,
        'net_total': net_total,
        'paid': paid,
        'tax': 0.00,
        'patient': patient,
        'insurance_name': insurance_names_str,
        'balance': balance
    })

    pdf_file = HTML(string=html_template).write_pdf()
    response = HttpResponse(pdf_file, content_type='application/pdf')
    # Hint browser to render inline in a new tab
    response['Content-Disposition'] = f'inline; filename="invoice_report_{invoice_id}.pdf"'

    return response
def cash_account_positions(start_date=None, end_date=None):
    """
    Each sub-account's position over the selected days: the balance brought
    forward at the start of `start_date`, the money in and out during the
    range, and the balance at the end of `end_date`. Either date may be left
    out; with neither, it is the account's whole history and `balance` equals
    SubAccount.balance.

    It counts money the way SubAccount.balance does -- whole receipts, supplier
    payments and transfers -- so a row always reads
    opening + debit - credit = balance. A receipt counts on its payment date,
    or the day it was entered when it has none.
    """
    from django.db.models.functions import Coalesce, TruncDate
    from inventory.models import SupplierPaymentReceipt

    during = Q()
    if start_date:
        during &= Q(day__gte=start_date)
    if end_date:
        during &= Q(day__lte=end_date)
    before = Q(day__lt=start_date) if start_date else None

    def totals(qs, account_field, amount_field):
        """{account id: (amount before the range, amount during it)}"""
        aggregates = {'during': Sum(amount_field, filter=during) if during else Sum(amount_field)}
        if before is not None:
            aggregates['before'] = Sum(amount_field, filter=before)
        rows = (qs.filter(**{f'{account_field}__isnull': False})
                .order_by().values(account_field).annotate(**aggregates))
        return {
            row[account_field]: (row.get('before') or Decimal('0'), row['during'] or Decimal('0'))
            for row in rows
        }

    receipt_day = Coalesce('payment_date', TruncDate('created_at'))
    received = totals(PaymentReceipt.objects.annotate(day=receipt_day), 'sub_account', 'total_amount')
    paid_out = totals(SupplierPaymentReceipt.objects.annotate(day=receipt_day), 'sub_account', 'total_amount')
    transfers = AccountTransfer.objects.annotate(day=F('transfer_date'))
    transferred_in = totals(transfers, 'to_account', 'amount')
    transferred_out = totals(transfers, 'from_account', 'amount')

    nothing = (Decimal('0'), Decimal('0'))
    positions = []
    for sa in SubAccount.objects.select_related('main_account').order_by('main_account__name', 'name'):
        r_before, r_during = received.get(sa.id, nothing)
        p_before, p_during = paid_out.get(sa.id, nothing)
        i_before, i_during = transferred_in.get(sa.id, nothing)
        o_before, o_during = transferred_out.get(sa.id, nothing)

        opening = (sa.opening_bal or Decimal('0')) + r_before - p_before + i_before - o_before
        money_in = r_during + i_during
        money_out = p_during + o_during
        positions.append({
            'id': sa.id,
            'main_account': sa.main_account.name if sa.main_account else '',
            'sub_account': sa.name,
            'active': sa.active,
            'opening_balance': opening,
            'total_debit': money_in,
            'total_credit': money_out,
            'balance': opening + money_in - money_out,
        })
    return positions


class AccountingSummaryView(APIView):
    """
    API View to summarize accounting data based on:
    - Payments received from patients/insurers
    - Payments made to suppliers
    """
    permission_classes = (IsDoctorUser | IsNurseUser | IsLabTechUser | IsReceptionistUser,)

    def get(self, request):
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')

        # Payments received allocations
        received_qs = PaymentAllocation.objects.select_related(
            'receipt__patient',
            'receipt__insurance',
            'receipt__sub_account__main_account',
            'receipt__sub_account__payment_mode',
            'receipt__payment_mode',
            'invoice_item__invoice',
        )

        # Payments made to suppliers allocations
        from inventory.models import SupplierPaymentAllocation
        supplier_paid_qs = SupplierPaymentAllocation.objects.select_related(
            'receipt__supplier',
            'receipt__payment_mode',
            'receipt__sub_account__main_account',
            'supplier_invoice',
        )

        if start_date:
            received_qs = received_qs.filter(
                Q(receipt__payment_date__gte=start_date) |
                Q(receipt__payment_date__isnull=True, receipt__created_at__date__gte=start_date)
            )
            supplier_paid_qs = supplier_paid_qs.filter(
                Q(receipt__payment_date__gte=start_date) |
                Q(receipt__payment_date__isnull=True, receipt__created_at__date__gte=start_date)
            )
        if end_date:
            received_qs = received_qs.filter(
                Q(receipt__payment_date__lte=end_date) |
                Q(receipt__payment_date__isnull=True, receipt__created_at__date__lte=end_date)
            )
            supplier_paid_qs = supplier_paid_qs.filter(
                Q(receipt__payment_date__lte=end_date) |
                Q(receipt__payment_date__isnull=True, receipt__created_at__date__lte=end_date)
            )
            
        # 1. Drill-down view: Individual transactions
        transactions = []
        for alloc in received_qs:
            # Prefer configured main account tag from payment mode, fallback to mode name.
            source_name = 'Main Account'
            sub_acct = getattr(alloc.receipt, 'sub_account', None)
            pay_mode = getattr(alloc.receipt, 'payment_mode', None)
            if sub_acct and sub_acct.main_account:
                source_name = sub_acct.main_account.name
            elif pay_mode and pay_mode.payment_mode:
                source_name = pay_mode.payment_mode

            customer_name = "Unknown"
            if alloc.receipt and alloc.receipt.patient:
                customer_name = f"{alloc.receipt.patient.first_name} {alloc.receipt.patient.second_name}"
            elif alloc.receipt and alloc.receipt.insurance:
                customer_name = alloc.receipt.insurance.name

            tx_date = alloc.receipt.payment_date or alloc.receipt.created_at.date()
            invoice_number = alloc.invoice_item.invoice.invoice_number if alloc.invoice_item and alloc.invoice_item.invoice else "N/A"
                
            transactions.append({
                'id': alloc.id,
                'date': tx_date,
                'invoice_number': invoice_number,
                'customer': customer_name,
                'tag': source_name,
                'sub_account': sub_acct.name if sub_acct else (pay_mode.payment_mode if pay_mode else source_name),
                'action': 'Received',
                'amount': alloc.amount_applied,
            })

        for alloc in supplier_paid_qs:
            # Use the sub_account directly from the receipt (this is the account the payment was made from)
            source_name = 'Main Account'
            sub_acct = getattr(alloc.receipt, 'sub_account', None)
            pay_mode = getattr(alloc.receipt, 'payment_mode', None)
            if sub_acct and sub_acct.main_account:
                source_name = sub_acct.main_account.name
            elif pay_mode and pay_mode.payment_mode:
                source_name = pay_mode.payment_mode

            supplier_name = "Unknown Supplier"
            if alloc.receipt and alloc.receipt.supplier:
                supplier_name = alloc.receipt.supplier.official_name or alloc.receipt.supplier.common_name

            tx_date = alloc.receipt.payment_date or alloc.receipt.created_at.date()
            invoice_number = alloc.supplier_invoice.invoice_no if alloc.supplier_invoice else "N/A"

            transactions.append({
                'id': f"sp-{alloc.id}",
                'date': tx_date,
                'invoice_number': invoice_number,
                'customer': supplier_name,
                'tag': source_name,
                'sub_account': sub_acct.name if sub_acct else (pay_mode.payment_mode if pay_mode else source_name),
                'action': 'Paid to Supplier',
                'amount': alloc.amount_applied,
            })

        # A transfer is two entries: money out of one account and into another.
        transfers_qs = AccountTransfer.objects.select_related(
            'from_account__main_account', 'to_account__main_account')
        if start_date:
            transfers_qs = transfers_qs.filter(transfer_date__gte=start_date)
        if end_date:
            transfers_qs = transfers_qs.filter(transfer_date__lte=end_date)

        for transfer in transfers_qs:
            for suffix, account, other, action_name, particulars in (
                ('out', transfer.from_account, transfer.to_account, 'Transfer Out', 'Transfer to'),
                ('in', transfer.to_account, transfer.from_account, 'Transfer In', 'Transfer from'),
            ):
                transactions.append({
                    'id': f"tr-{transfer.id}-{suffix}",
                    'date': transfer.transfer_date,
                    'invoice_number': transfer.reference,
                    'customer': f"{particulars} {other.name}",
                    'tag': account.main_account.name,
                    'sub_account': account.name,
                    'action': action_name,
                    'amount': transfer.amount,
                })

        # Latest first for readability
        transactions = sorted(transactions, key=lambda x: x['date'], reverse=True)
            
        # 2a. Sub-Account Aggregation: per (main_account, sub_account)
        sub_account_totals_dict = {}
        for trans in transactions:
            key = (trans['tag'], trans.get('sub_account', trans['tag']))
            if key not in sub_account_totals_dict:
                sub_account_totals_dict[key] = {
                    'main_account': trans['tag'],
                    'sub_account': trans.get('sub_account', trans['tag']),
                    'total_debited': 0,
                    'total_credited': 0,
                    'net_balance': 0,
                }
            amount = float(trans['amount'])
            if trans['action'] in ('Received', 'Transfer In'):
                sub_account_totals_dict[key]['total_debited'] += amount
                sub_account_totals_dict[key]['net_balance'] += amount
            else:
                sub_account_totals_dict[key]['total_credited'] += amount
                sub_account_totals_dict[key]['net_balance'] -= amount

        sub_account_totals = sorted(
            sub_account_totals_dict.values(),
            key=lambda x: (x['main_account'], x['sub_account'])
        )

        # 2b. Bird's Eye View: Departmental Aggregation
        totals_dict = {}
        for trans in transactions:
            tag = trans['tag']
            if tag not in totals_dict:
                totals_dict[tag] = {
                    'tag': tag,
                    'total_debited': 0,
                    'total_credited': 0,
                    'net_balance': 0
                }
            
            amount = float(trans['amount'])
            if trans['action'] in ('Received', 'Transfer In'):
                totals_dict[tag]['total_debited'] += amount
                totals_dict[tag]['net_balance'] += amount
            else:
                totals_dict[tag]['total_credited'] += amount
                totals_dict[tag]['net_balance'] -= amount
            
        # Convert dictionary to list
        totals = list(totals_dict.values())
        
        # Calculate Grand Totals
        grand_total = sum(t['net_balance'] for t in totals)
        if totals:
            totals.append({
                'tag': 'TOTAL',
                'total_debited': sum(t['total_debited'] for t in totals),
                'total_credited': sum(t['total_credited'] for t in totals),
                'net_balance': grand_total,
                'is_summary': True
            })

        return Response({
            'totals': totals,
            'sub_account_totals': list(sub_account_totals),
            # Opening and closing balances for the selected days, per sub-account.
            'account_positions': cash_account_positions(start_date, end_date),
            'transactions': transactions
        })


def download_accounting_summary_pdf(request):
    """
    Generate a PDF report for the Cash & Cash Equivalents dashboard.

    Query params:
    - start_date, end_date: date filters
    - report: 'summary' | 'transactions' | 'both' (default: 'both')
    - filter_main: main account name to filter transactions
    - filter_sub: sub account name to filter transactions
    """
    from decimal import Decimal

    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    report_type = request.GET.get('report', 'both')
    filter_main = request.GET.get('filter_main')
    filter_sub = request.GET.get('filter_sub')

    # Re-use the AccountingSummaryView logic via an internal call
    # Build a fake request with the same query params
    from django.test import RequestFactory
    factory = RequestFactory()
    fake_request = factory.get('/billing/accounting-summary/', {
        k: v for k, v in {
            'start_date': start_date,
            'end_date': end_date,
        }.items() if v
    })
    fake_request.user = request.user

    view = AccountingSummaryView()
    view.request = fake_request
    response = view.get(fake_request)
    data = response.data

    transactions = data.get('transactions', [])

    # Sub-account summary rows: balances as at the selected days, not today's.
    sub_account_rows = data.get('account_positions', [])

    summary_totals = {
        'opening_balance': sum(r['opening_balance'] for r in sub_account_rows),
        'total_debit': sum(r['total_debit'] for r in sub_account_rows),
        'total_credit': sum(r['total_credit'] for r in sub_account_rows),
        'balance': sum(r['balance'] for r in sub_account_rows),
    }

    # Group sub-account rows by main_account for the summary table
    from collections import OrderedDict
    grouped_accounts = OrderedDict()
    for row in sub_account_rows:
        ma = row['main_account']
        if ma not in grouped_accounts:
            grouped_accounts[ma] = {
                'main_account': ma,
                'opening_balance': Decimal('0'),
                'total_debit': Decimal('0'),
                'total_credit': Decimal('0'),
                'balance': Decimal('0'),
                'sub_accounts': [],
            }
        grouped_accounts[ma]['opening_balance'] += row['opening_balance']
        grouped_accounts[ma]['total_debit'] += row['total_debit']
        grouped_accounts[ma]['total_credit'] += row['total_credit']
        grouped_accounts[ma]['balance'] += row['balance']
        grouped_accounts[ma]['sub_accounts'].append(row)
    grouped_accounts_list = list(grouped_accounts.values())

    # Apply transaction filter
    filter_label = None
    if filter_main and filter_sub:
        filter_label = f"{filter_main} › {filter_sub}"
        transactions = [t for t in transactions if t['tag'] == filter_main and t.get('sub_account') == filter_sub]
    elif filter_main:
        filter_label = filter_main
        transactions = [t for t in transactions if t['tag'] == filter_main]

    # Convert amounts to Decimal for the money template filter
    for tx in transactions:
        tx['amount'] = Decimal(str(tx.get('amount', 0)))

    transactions_total = sum(tx['amount'] for tx in transactions)

    # Date range label
    if start_date and end_date:
        date_range = f"Period: {start_date} to {end_date}"
    elif start_date:
        date_range = f"From: {start_date}"
    elif end_date:
        date_range = f"Up to: {end_date}"
    else:
        date_range = "All dates"

    title_map = {
        'summary': 'Cash & Cash Equivalents — Account Summary',
        'transactions': 'Cash & Cash Equivalents — Transactions',
        'both': 'Cash & Cash Equivalents Report',
    }

    company = Company.current()
    company_logo_url = (
        request.build_absolute_uri(company.logo.url)
        if company and getattr(company, 'logo', None) and company.logo
        else None
    )

    html_template = get_template('accounting_summary.html').render({
        'company': company,
        'company_logo_url': company_logo_url,
        'title': title_map.get(report_type, title_map['both']),
        'date_range': date_range,
        'report_type': report_type,
        'sub_account_rows': sub_account_rows,
        'grouped_accounts': grouped_accounts_list,
        'totals': summary_totals,
        'transactions': transactions,
        'transactions_total': transactions_total,
        'filter_label': filter_label,
    })

    pdf_file = HTML(string=html_template).write_pdf()
    response = HttpResponse(pdf_file, content_type='application/pdf')
    response['Content-Disposition'] = f'filename="accounting_summary.pdf"'
    return response


class AccountStatementView(APIView):
    """
    A credit account's statement: ?start=YYYY-MM-DD&end=YYYY-MM-DD, the current
    month by default. ?download=pdf answers the PDF to send them.
    """
    permission_classes = (IsDoctorUser | IsNurseUser | IsLabTechUser | IsReceptionistUser,)

    def get(self, request, account_id):
        from company.models import InsuranceCompany
        from .statements import account_statement

        account = get_object_or_404(InsuranceCompany, pk=account_id)
        try:
            start = request.query_params.get('start')
            end = request.query_params.get('end')
            start = _dt.date.fromisoformat(start) if start else None
            end = _dt.date.fromisoformat(end) if end else None
        except ValueError:
            return Response({"detail": "start and end must be dates, YYYY-MM-DD."},
                            status=status.HTTP_400_BAD_REQUEST)
        if (start is None) != (end is None):
            return Response({"detail": "Give both start and end, or neither."},
                            status=status.HTTP_400_BAD_REQUEST)
        if start and end < start:
            return Response({"detail": "end is before start."}, status=status.HTTP_400_BAD_REQUEST)

        statement = account_statement(account, start, end)
        if request.query_params.get('download') != 'pdf':
            return Response(statement)

        company = Company.current()
        company_logo_url = request.build_absolute_uri(company.logo.url) if company and company.logo else None
        html_template = get_template('account_statement.html').render({
            'company_logo_url': company_logo_url,
            'company': company,
            'statement': statement,
        })
        pdf_file = HTML(string=html_template).write_pdf()
        response = HttpResponse(pdf_file, content_type='application/pdf')
        response['Content-Disposition'] = (
            f'filename="statement_{account.id}_{statement["start"]:%Y%m%d}_{statement["end"]:%Y%m%d}.pdf"')
        return response


class IntegrationsStatusView(APIView):
    """Which outside services are switched on, so screens offer only those. Any signed-in user."""

    def get(self, request):
        from integrations import etims, mpesa

        return Response({'mpesa': mpesa.is_configured(), 'etims': etims.is_configured()})


class MpesaStkPushView(APIView):
    """
    Prompt the customer's phone to pay an invoice by M-Pesa. Answers 503 when
    M-Pesa isn't configured, so the cashier falls back to entering the code.
    """
    permission_classes = (IsDoctorUser | IsNurseUser | IsLabTechUser | IsReceptionistUser,)

    def post(self, request):
        from integrations.mpesa import MpesaNotConfigured
        from .mpesa import MpesaRequestError, request_payment
        from .serializers import MpesaPaymentRequestSerializer, MpesaStkPushRequestSerializer

        req = MpesaStkPushRequestSerializer(data=request.data)
        req.is_valid(raise_exception=True)
        invoice = get_object_or_404(Invoice, pk=req.validated_data['invoice_id'])
        try:
            push = request_payment(
                invoice=invoice, phone=req.validated_data['phone'],
                amount=req.validated_data.get('amount'), requested_by=request.user)
        except MpesaNotConfigured as exc:
            return Response({'detail': str(exc), 'configured': False},
                            status=status.HTTP_503_SERVICE_UNAVAILABLE)
        except MpesaRequestError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(MpesaPaymentRequestSerializer(push).data, status=status.HTTP_201_CREATED)


class MpesaPaymentRequestView(APIView):
    """Where a push has got to, for the cashier's screen to poll."""
    permission_classes = (IsDoctorUser | IsNurseUser | IsLabTechUser | IsReceptionistUser,)

    def get(self, request, request_id):
        from .models import MpesaPaymentRequest
        from .serializers import MpesaPaymentRequestSerializer

        push = get_object_or_404(MpesaPaymentRequest, pk=request_id)
        return Response(MpesaPaymentRequestSerializer(push).data)


class MpesaCallbackView(APIView):
    """
    Safaricom's confirmation of an STK push. Unauthenticated, as Safaricom
    calls it; the secret token in the URL is what makes it trusted. Always
    answers "accepted" so Safaricom doesn't retry a callback we have handled.
    """
    authentication_classes = ()
    permission_classes = ()

    def post(self, request, token):
        import hmac

        from .mpesa import handle_callback

        expected = settings.MPESA_CALLBACK_TOKEN
        if not expected or not hmac.compare_digest(str(token), str(expected)):
            return Response({'ResultCode': 1, 'ResultDesc': 'Rejected'}, status=status.HTTP_403_FORBIDDEN)
        try:
            handle_callback(request.data)
        except Exception:
            import logging
            logging.getLogger(__name__).exception("M-Pesa callback failed")
        return Response({'ResultCode': 0, 'ResultDesc': 'Accepted'})
