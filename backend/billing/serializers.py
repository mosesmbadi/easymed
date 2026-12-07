from decimal import Decimal

from rest_framework import serializers
from django.core.exceptions import ValidationError
from authperms.permissions import IsSystemsAdminUser
from .models import (
    CreditNote, CreditNoteLine,
    Invoice, InvoiceItem,
    PaymentMode,
    PaymentReceipt, PaymentAllocation,
    AccountTransfer, MainAccount, SubAccount, MpesaPaymentRequest,
)


class InvoiceItemSerializer(serializers.ModelSerializer):
    category = serializers.SerializerMethodField()
    item_name = serializers.SerializerMethodField()
    item_code = serializers.SerializerMethodField()
    payment_mode_name = serializers.SerializerMethodField()
    insurance_company_id = serializers.SerializerMethodField()
    sale_price = serializers.SerializerMethodField()
    price_source = serializers.SerializerMethodField()
    insurer_amount = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    source_tag_name = serializers.CharField(source='source_tag.name', read_only=True)
    net_amount = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model = InvoiceItem
        fields = '__all__'
        # Money is worked out by the server from the item, the quantity and the
        # payment mode. A client that could post its own totals is a client that
        # can bill any amount it likes, and the till was already sending figures
        # the model then quietly recomputed -- so say plainly that they are the
        # server's to set.
        read_only_fields = ['unit_price', 'item_amount', 'patient_amount', 'actual_total',
                            'invoice_discount', 'credited_amount']

    def validate_discount(self, value):
        current = self.instance.discount if self.instance else 0
        request = self.context.get('request')
        if value != current and not (request and IsSystemsAdminUser().has_permission(request, None)):
            raise serializers.ValidationError("Only an admin can give a discount.")
        return value

    def get_category(self, obj):
        item = obj.item
        return item.category if item else None
    
    def get_item_name(self, obj):
        item = obj.item
        return item.name if item else None

    def get_item_code(self, obj):
        item = obj.item
        return item.item_code if item else None
    
    def get_payment_mode_name(self, obj):
        payment_mode = obj.payment_mode
        return payment_mode.payment_mode if payment_mode  else None

    def get_insurance_company_id(self, obj):
        payment_mode = obj.payment_mode
        return payment_mode.insurance_id if payment_mode  else None
    
    def get_price_source(self, obj):
        """'insurance', 'cash', 'cash_fallback' or 'account_list_price'; see InvoiceItem."""
        return obj.price_source

    def get_sale_price(self, obj):
        """
        Per-unit price for display: what the line was charged at.

        Read off the line's own frozen `unit_price`, so a billed invoice keeps
        showing what it was sold at rather than re-quoting today's price list.
        Only an unpriced line falls back to the live price.

        Note: item_amount = sale_price x quantity.
        """
        try:
            return obj.sale_price or 0
        except Exception:
            return 0
    
    def create(self, validated_data):
        """Auto-assign the default (Cash) payment mode when none is provided."""
        if not validated_data.get('payment_mode'):
            default_payment_mode = PaymentMode.get_default()
            if default_payment_mode:
                validated_data['payment_mode'] = default_payment_mode
        
        return super().create(validated_data)
    
    def save(self, **kwargs):
        try:
            return super().save(**kwargs)
        except ValidationError as e:
            raise serializers.ValidationError({'detail': str(e)})


class InvoiceSerializer(serializers.ModelSerializer):
    invoice_items = InvoiceItemSerializer(many=True, read_only=True)
    patient_name = serializers.SerializerMethodField()
    patient_full_name = serializers.SerializerMethodField()
    payment_receipts = serializers.SerializerMethodField()
    line_discount = serializers.SerializerMethodField()
    invoice_discount = serializers.SerializerMethodField()
    credited_amount = serializers.SerializerMethodField()
    amount_paid = serializers.SerializerMethodField()
    balance = serializers.SerializerMethodField()
    patient_balance = serializers.SerializerMethodField()

    # Summed from the lines `with_invoice_relations()` prefetches, so a list of
    # invoices costs no query per invoice.
    def get_line_discount(self, obj):
        return sum((line.discount for line in obj.invoice_items.all()), 0)

    def get_invoice_discount(self, obj):
        return sum((line.invoice_discount for line in obj.invoice_items.all()), 0)

    def get_credited_amount(self, obj):
        return sum((line.credited_amount for line in obj.invoice_items.all()), 0)

    def get_amount_paid(self, obj):
        """Everything receipted against the invoice's lines, by any payer."""
        return sum((allocation.amount_applied
                    for line in obj.invoice_items.all()
                    for allocation in line.allocations.all()), Decimal('0'))

    def get_balance(self, obj):
        """
        What is still to be collected, from anyone: each line's value after
        discounts and credit notes, less what has been receipted against it.
        Unbilled lines count, since they keep the invoice open too.
        """
        return sum((max(Decimal('0'), line.net_amount - sum(
                        (allocation.amount_applied for allocation in line.allocations.all()), Decimal('0')))
                    for line in obj.invoice_items.all()), Decimal('0'))

    def get_patient_balance(self, obj):
        """The patient's own share still unpaid: cash lines in full, co-pays on insured ones."""
        return sum((max(Decimal('0'), (line.patient_amount or Decimal('0')) - sum(
                        (a.amount_applied for a in line.allocations.all() if a.receipt.insurance_id is None),
                        Decimal('0')))
                    for line in obj.invoice_items.all()), Decimal('0'))

    def get_patient_name(self, obj):
        return obj.patient.first_name if obj.patient else None

    def get_patient_full_name(self, obj):
        return obj.patient.display_name if obj.patient else None

    def get_payment_receipts(self, obj):
        """
        Get all unique payment receipts that have allocations to this invoice's items.
        Returns a list of receipt IDs.

        Read from the allocations `with_invoice_relations()` prefetches, so a
        list of invoices costs no query per invoice.
        """
        receipt_ids = sorted({
            allocation.receipt_id
            for line in obj.invoice_items.all()
            for allocation in line.allocations.all()
        })
        return [{'id': rid} for rid in receipt_ids]

    class Meta:
        model = Invoice
        fields = ['id', 'invoice_number', 'invoice_date', 'patient',
                'invoice_items', 'cash_paid', 'total_cash', 'patient_name', 'patient_full_name',
                'invoice_amount', 'status', 'invoice_description',
                'invoice_file', 'invoice_created_at', 'invoice_updated_at', 'payment_receipts',
                'line_discount', 'invoice_discount', 'credited_amount', 'amount_paid', 'balance',
                'patient_balance']
        # Paid or pending is the server's to decide, from the receipts against
        # the lines (billing.adjustments.refresh_invoice_status). A client that
        # could set it could close an invoice nobody paid, and send it to KRA
        # as a sale.
        read_only_fields = ['invoice_number', 'status']


class InvoiceDiscountSerializer(serializers.Serializer):
    amount = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=0)


class CreditNoteLineSerializer(serializers.ModelSerializer):
    item_name = serializers.CharField(source='invoice_item.item.name', read_only=True)

    class Meta:
        model = CreditNoteLine
        fields = ['id', 'invoice_item', 'item_name', 'amount', 'patient_amount',
                  'payer_amount', 'restocked']


class CreditNoteSerializer(serializers.ModelSerializer):
    lines = CreditNoteLineSerializer(many=True, read_only=True)
    invoice_number = serializers.CharField(source='invoice.invoice_number', read_only=True)
    patient = serializers.IntegerField(source='invoice.patient_id', read_only=True)
    patient_name = serializers.SerializerMethodField()
    issued_by_name = serializers.SerializerMethodField()

    class Meta:
        model = CreditNote
        fields = ['id', 'credit_note_number', 'invoice', 'invoice_number', 'patient', 'patient_name',
                  'reason', 'total_amount', 'refund_due', 'issued_by', 'issued_by_name',
                  'issued_at', 'lines']
        read_only_fields = fields

    def get_patient_name(self, obj):
        return obj.invoice.patient.display_name if obj.invoice.patient_id else None

    def get_issued_by_name(self, obj):
        user = obj.issued_by
        return f"{user.first_name} {user.last_name}".strip() if user else None


class IssueCreditNoteLineSerializer(serializers.Serializer):
    invoice_item = serializers.IntegerField()
    # Left out, the line's whole remaining value is credited.
    amount = serializers.DecimalField(
        max_digits=10, decimal_places=2, min_value=Decimal('0.01'), required=False, allow_null=True)


class IssueCreditNoteSerializer(serializers.Serializer):
    invoice = serializers.PrimaryKeyRelatedField(queryset=Invoice.objects.all())
    reason = serializers.CharField(max_length=255)
    # Left out, every billed line on the invoice is credited in full.
    lines = IssueCreditNoteLineSerializer(many=True, required=False)
    restock = serializers.BooleanField(default=True)


class PaymentModeSerializer(serializers.ModelSerializer):
    insurance_company_name = serializers.SerializerMethodField()
    # Which kind of credit account the mode bills, for a mode that bills one.
    account_type = serializers.SerializerMethodField()
    
    class Meta:
        model = PaymentMode 
        fields = '__all__'
        
    def get_insurance_company_name(self, obj):
        return obj.insurance.name if obj.insurance else None

    def get_account_type(self, obj):
        return obj.insurance.account_type if obj.insurance else None



class PaymentAllocationSerializer(serializers.ModelSerializer):
    invoice_id = serializers.IntegerField(source='invoice_item.invoice.id', read_only=True)
    invoice_number = serializers.CharField(source='invoice_item.invoice.invoice_number', read_only=True)

    class Meta:
        model = PaymentAllocation
        fields = ['invoice_item', 'invoice_id', 'invoice_number', 'amount_applied', 'applied_at']


class PaymentReceiptSerializer(serializers.ModelSerializer):
    allocations = PaymentAllocationSerializer(many=True, read_only=True)
    insurance_name = serializers.SerializerMethodField()
    patient_name = serializers.SerializerMethodField()
    payment_mode_name = serializers.SerializerMethodField()
    sub_account_name = serializers.SerializerMethodField()
    invoice_numbers = serializers.SerializerMethodField()
    invoice_ids = serializers.SerializerMethodField()
    # Money on the receipt that sits on no invoice yet: the customer's credit.
    allocated_amount = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    unallocated_amount = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)

    class Meta:
        model = PaymentReceipt
        fields = ['id', 'patient', 'patient_name', 'insurance', 'insurance_name', 
                  'sub_account', 'sub_account_name', 'payment_mode', 'payment_mode_name',
                  'invoice_numbers', 'invoice_ids',
                  'total_amount', 'allocated_amount', 'unallocated_amount',
                  'reference_number', 'payment_date',
                  'created_at', 'allocations']

    def get_payment_mode_name(self, obj):
        if obj.sub_account and obj.sub_account.payment_mode:
            return obj.sub_account.payment_mode.payment_mode
        if obj.payment_mode:
            return obj.payment_mode.payment_mode
        return None

    def get_sub_account_name(self, obj):
        return obj.sub_account.name if obj.sub_account else None

    def get_insurance_name(self, obj):
        return obj.insurance.name if obj.insurance else None
    
    def get_patient_name(self, obj):
        if not obj.patient:
            return None

        first_name = getattr(obj.patient, 'first_name', '') or ''
        # Patient model uses `second_name`; keep `last_name` fallback for compatibility.
        second_name = getattr(obj.patient, 'second_name', None)
        if second_name is None:
            second_name = getattr(obj.patient, 'last_name', '') or ''

        full_name = f"{first_name} {second_name}".strip()
        return full_name or None

    def get_invoice_numbers(self, obj):
        invoice_numbers = obj.allocations.values_list(
            'invoice_item__invoice__invoice_number', flat=True
        ).distinct()
        return [num for num in invoice_numbers if num]

    def get_invoice_ids(self, obj):
        invoice_ids = obj.allocations.values_list(
            'invoice_item__invoice_id', flat=True
        ).distinct()
        return list(invoice_ids)


class AllocatePaymentRequestSerializer(serializers.Serializer):
    patient_id = serializers.IntegerField(required=False, allow_null=True)
    insurance_id = serializers.IntegerField(required=False, allow_null=True)
    invoice_ids = serializers.ListField(child=serializers.IntegerField(), allow_empty=False)
    sub_account = serializers.IntegerField()
    amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    reference_number = serializers.CharField(max_length=100)
    # No payment_date: a payment is dated the day it is recorded, by the
    # server. Letting the cashier pick the date would let money be booked
    # into a day that has already been reconciled.

    def validate(self, data):
        # Ensure either patient_id or insurance_id is provided, but not both
        patient_id = data.get('patient_id')
        insurance_id = data.get('insurance_id')
        
        if not patient_id and not insurance_id:
            raise serializers.ValidationError(
                "Either patient_id or insurance_id must be provided."
            )
        
        if patient_id and insurance_id:
            raise serializers.ValidationError(
                "Cannot provide both patient_id and insurance_id."
            )
        
        return data


class ApplyReceiptCreditSerializer(serializers.Serializer):
    invoice_ids = serializers.ListField(child=serializers.IntegerField(), allow_empty=False)


class SubAccountSerializer(serializers.ModelSerializer):
    main_account_name = serializers.CharField(source='main_account.name', read_only=True)
    payment_mode_name = serializers.CharField(source='payment_mode.payment_mode', read_only=True)
    balance = serializers.DecimalField(max_digits=15, decimal_places=2, read_only=True)

    class Meta:
        model = SubAccount
        fields = '__all__'


class MainAccountSerializer(serializers.ModelSerializer):
    subaccounts = SubAccountSerializer(many=True, read_only=True)
    total_balance = serializers.DecimalField(max_digits=15, decimal_places=2, read_only=True)

    class Meta:
        model = MainAccount
        fields = '__all__'


class AccountTransferSerializer(serializers.ModelSerializer):
    reference = serializers.ReadOnlyField()
    from_account_name = serializers.CharField(source='from_account.name', read_only=True)
    to_account_name = serializers.CharField(source='to_account.name', read_only=True)
    reversal_of_reference = serializers.CharField(source='reversal_of.reference', read_only=True, default=None)
    reversed_by_reference = serializers.SerializerMethodField()
    created_by_name = serializers.SerializerMethodField()

    class Meta:
        model = AccountTransfer
        fields = ['id', 'reference', 'from_account', 'from_account_name', 'to_account', 'to_account_name',
                  'amount', 'transfer_date', 'note', 'reversal_of', 'reversal_of_reference',
                  'reversed_by_reference', 'created_by', 'created_by_name', 'created_at']
        read_only_fields = fields

    def get_reversed_by_reference(self, obj):
        reversal = getattr(obj, 'reversed_by', None)
        return reversal.reference if reversal else None

    def get_created_by_name(self, obj):
        user = obj.created_by
        return f"{user.first_name} {user.last_name}".strip() if user else None


class MakeAccountTransferSerializer(serializers.Serializer):
    from_account = serializers.PrimaryKeyRelatedField(queryset=SubAccount.objects.all())
    to_account = serializers.PrimaryKeyRelatedField(queryset=SubAccount.objects.all())
    amount = serializers.DecimalField(max_digits=15, decimal_places=2, min_value=Decimal('0.01'))
    # Left out, the transfer is dated today.
    transfer_date = serializers.DateField(required=False, allow_null=True)
    note = serializers.CharField(max_length=255, required=False, allow_blank=True, default='')


class MpesaPaymentRequestSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = MpesaPaymentRequest
        fields = ['id', 'invoice', 'phone', 'amount', 'status', 'status_display',
                  'mpesa_receipt_number', 'result_description', 'receipt', 'created_at']
        read_only_fields = fields


class MpesaStkPushRequestSerializer(serializers.Serializer):
    invoice_id = serializers.IntegerField()
    phone = serializers.CharField(max_length=20)
    amount = serializers.DecimalField(max_digits=12, decimal_places=2, required=False, allow_null=True)
