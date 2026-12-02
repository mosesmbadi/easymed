import pdb
from random import randrange, choices

from django.core.exceptions import ObjectDoesNotExist
from django.db import transaction

from inventory.models import Item
from rest_framework import serializers
from rest_framework.exceptions import NotFound

from django.utils import timezone

from billing.models import PaymentMode
from company.models import InsuranceCompany
from customuser.models import CustomUser
from patient.models import Patient
from inventory.services import stock as stock_service
from .rich_text import MAX_RICH_TEXT_LENGTH, has_content, rich_text_html
from .models import (
    LabReagent,
    LabTestRequest,
    LabTestProfile,
    LabEquipment,
    PublicLabTestRequest,
    LabTestPanel,
    LabTestRequestPanel,
    ProcessTestRequest,
    PatientSample,
    Specimen,
    SpecimenConsumable,
    PatientSampleConsumable,
    TestPanelReagent,
    LabTestInterpretation,
    ReferenceValue,
    ReagentConsumptionLog,
    LabSettings,
    Archive,
    ArchiveComponent,
    ArchiveSection,
    ArchiveRack,
    ArchivePosition,
    PatientSampleArchive,
    DisposedSample,
    RetestSample,
    ReleasedSample,
    SampleConsignment,
    )


class ReagentStockSerializer(serializers.Serializer):
    """
    Reagent availability derived from the stock ledger.

    Replaces the old TestKitCounter table: the number is computed from
    StockMovement rather than maintained as a second copy of the same quantity.
    """
    id = serializers.IntegerField(read_only=True)
    reagent_item = serializers.IntegerField(read_only=True)
    reagent_name = serializers.CharField(read_only=True)
    reagent_code = serializers.CharField(read_only=True)
    available_tests = serializers.IntegerField(read_only=True)
    available_stock = serializers.IntegerField(read_only=True)
    minimum_threshold = serializers.IntegerField(read_only=True)
    is_low_stock = serializers.BooleanField(read_only=True)
    is_out_of_stock = serializers.BooleanField(read_only=True)
    stock_status = serializers.CharField(read_only=True)
    stock_percentage = serializers.FloatField(read_only=True)


# Historical names kept so existing imports and routes keep working.
TestKitCounterSerializer = ReagentStockSerializer
LowStockReagentSerializer = ReagentStockSerializer


class LabReagentSerializer(serializers.ModelSerializer):
    class Meta:
        model = LabReagent
        fields = '__all__'


class PublicLabTestRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = PublicLabTestRequest
        fields = '__all__'

class LabEquipmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = LabEquipment
        fields = '__all__'

def _new_lab_billing_item(name, desc):
    """A Lab Test catalogue entry for the lab to bill against, tagged to the Lab."""
    from inventory.models import Department, ItemDepartment
    from inventory.utils import generate_unique_item_code

    item, _ = Item.objects.get_or_create(
        name=name, category='Lab Test', units_of_measure='test',
        defaults={'desc': desc, 'item_code': generate_unique_item_code()})
    lab = Department.objects.filter(name__iexact='Lab').first()
    if lab:
        ItemDepartment.objects.get_or_create(
            item=item, department=lab, defaults={'is_primary': True})
    return item


class LabTestProfileSerializer(serializers.ModelSerializer):
    """
    A profile, where it sits under its parent, and what requesting it costs.

    Pricing a profile opens a billing item for it, so insurers can agree a rate
    for it like anything else on the price list.
    """
    parent_name = serializers.ReadOnlyField(source='parent.name')
    full_name = serializers.ReadOnlyField()
    sale_price = serializers.DecimalField(
        max_digits=12, decimal_places=2, required=False, allow_null=True, min_value=0,
        help_text="Charged once each time the profile is requested.")

    class Meta:
        model = LabTestProfile
        fields = '__all__'
        read_only_fields = ['item']

    def validate_parent(self, parent):
        if parent and self.instance and self.instance.pk in {p.pk for p in parent.lineage()}:
            raise serializers.ValidationError(
                "A profile can't sit under itself or one of its own sub profiles.")
        return parent

    def _apply_price(self, profile, sale_price):
        if sale_price is None or (not profile.item_id and not sale_price):
            return
        if not profile.item_id:
            profile.item = _new_lab_billing_item(
                f"{profile.name} (Profile)", f"{profile.name} test profile")
            profile.save(update_fields=['item'])
        request = self.context.get('request')
        user = getattr(request, 'user', None)
        profile.set_sale_price(sale_price, created_by=user if user and user.is_authenticated else None)

    def create(self, validated_data):
        sale_price = validated_data.pop('sale_price', None)
        with transaction.atomic():
            profile = super().create(validated_data)
            self._apply_price(profile, sale_price)
        return profile

    def update(self, instance, validated_data):
        sale_price = validated_data.pop('sale_price', None)
        with transaction.atomic():
            profile = super().update(instance, validated_data)
            # The invoice line prints the item's name, so it follows the profile's.
            if profile.item_id and 'name' in validated_data:
                Item.objects.filter(pk=profile.item_id).update(name=f"{profile.name} (Profile)")
                profile.item.refresh_from_db()
            self._apply_price(profile, sale_price)
        return profile

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['sale_price'] = instance.sale_price
        # Itself, or the main profile above it that is ordered whole. The order
        # screens lock its panels on, and only offer the locking profile itself.
        lock = instance.locked_by()
        data['locked_by'] = lock.pk if lock else None
        data['locked_by_name'] = lock.name if lock else None
        return data


def check_whole_profiles(panels):
    """
    Refuse an order that leaves panels off a profile ordered as a whole.

    Works from the panels alone, so it holds whichever profiles the screen says
    were picked: a panel under a locked profile brings in all of that profile.
    """
    picked = {panel.pk for panel in panels}
    checked, problems = set(), []
    for panel in panels:
        lock = panel.test_profile.locked_by()
        if lock is None or lock.pk in checked:
            continue
        checked.add(lock.pk)
        missing = [p.name for p in lock.panels_in_report_order() if p.pk not in picked]
        if missing:
            problems.append(
                f"{lock.name} is ordered as a whole. Add {', '.join(missing)}, "
                f"or leave {lock.name} off.")
    if problems:
        raise serializers.ValidationError(problems)
    return panels


class RichTextField(serializers.CharField):
    """Formatted text, cleaned on the way in and again on the way out, so the
    screens can display it as HTML whatever got into the database."""

    def to_internal_value(self, data):
        return rich_text_html(super().to_internal_value(data))

    def to_representation(self, value):
        return rich_text_html(value)


class LabTestRequestPanelSerializer(serializers.ModelSerializer):
    auto_interpretation = RichTextField(required=False, allow_null=True, allow_blank=True)
    test_panel_name = serializers.ReadOnlyField(source='test_panel.name')
    item = serializers.CharField(source='test_panel.item.id', read_only=True)
    sale_price = serializers.SerializerMethodField()
    patient_name = serializers.SerializerMethodField()
    patient_age = serializers.SerializerMethodField()
    patient_sex = serializers.SerializerMethodField()
    reference_values = serializers.SerializerMethodField()
    is_qualitative = serializers.ReadOnlyField(source='test_panel.is_qualitative')
    is_quantitative = serializers.ReadOnlyField(source='test_panel.is_quantitative')
    tat = serializers.DurationField(source='test_panel.tat', read_only=True)
    # Only the edit-result action changes these.
    is_edited = serializers.BooleanField(read_only=True)
    last_edit = serializers.SerializerMethodField()

    def get_last_edit(self, instance):
        if not instance.is_edited:
            return None
        edit = instance.edits.select_related('edited_by').first()
        if not edit:
            return None
        return {
            'previous_result': edit.previous_result,
            'new_result': edit.new_result,
            'reason': edit.reason,
            'edited_by': edit.edited_by.get_fullname().strip() if edit.edited_by else None,
            'edited_on': edit.edited_on,
        }

    def get_sale_price(self, instance):
        item = instance.test_panel.item if instance.test_panel else None
        return item.current_sale_price if item else None
        
    def get_patient_name(self, instance):
        if instance.patient_sample and instance.patient_sample.process:
            patient = instance.patient_sample.process.attendanceprocess.patient
            return patient.display_name if patient else None
        return None

    def get_patient_age(self, instance):
        if instance.patient_sample and instance.patient_sample.process:
            patient = instance.patient_sample.process.attendanceprocess.patient
            return patient.age if patient else None
        return None

    def get_patient_sex(self, instance):
        if instance.patient_sample and instance.patient_sample.process:
            patient = instance.patient_sample.process.attendanceprocess.patient
            return patient.gender if patient else None
        return None
    
    def get_reference_values(self, instance):
        patient = self._get_patient(instance)
        if not patient:
            return None

        return instance.test_panel.get_reference_values(patient)


    def _get_patient(self, instance):
        # Helper method to get the patient object
        if instance.patient_sample and instance.patient_sample.process:
            return instance.patient_sample.process.attendanceprocess.patient
        return None
    
    class Meta:
        model = LabTestRequestPanel
        fields = [
            'id',
            'result',
            'result_approved',
            'test_panel',
            'test_panel_name', 
            'item', 
            'sale_price', 
            'patient_name', 
            'patient_age', 
            'patient_sex',
            'reference_values',
            'lab_test_request',
            'is_billed',
            'is_quantitative',
            'is_qualitative',
            'tat',
            'auto_interpretation',
            'clinical_action',
            'requires_attention',
            'is_edited',
            'last_edit',
        ]


class LabResultEditSerializer(serializers.Serializer):
    """Input for editing an entered result: the new value and why."""
    result = serializers.CharField(max_length=45, trim_whitespace=True)
    reason = serializers.CharField(trim_whitespace=True)


class LabTestRequestSerializer(serializers.ModelSerializer):
    patient_first_name = serializers.ReadOnlyField(source='patient.first_name')
    patient_last_name = serializers.ReadOnlyField(source='patient.second_name')
    test_profile_name = serializers.ReadOnlyField(source='test_profile.name')
    requested_by_name = serializers.ReadOnlyField(source='requested_by.get_fullname')
    category = serializers.CharField(source='test_profile.category', read_only=True)
    

    class Meta:
        model = LabTestRequest
        fields = "__all__"


class ProcessTestRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProcessTestRequest
        fields = '__all__'


class PatientSampleSerializer(serializers.ModelSerializer):
    specimen_name = serializers.SerializerMethodField()
    is_archived = serializers.SerializerMethodField()
    is_disposed = serializers.SerializerMethodField()
    is_retested = serializers.SerializerMethodField()
    is_released = serializers.SerializerMethodField()
    consumables = serializers.SerializerMethodField()
    consumables_used = serializers.SerializerMethodField()
    # The visit the sample was taken on, so the sample list can show the
    # visit and patient without loading every visit to look them up. Views
    # select_related('process__attendanceprocess__patient__referred_from').
    track_number = serializers.SerializerMethodField()
    patient_name = serializers.SerializerMethodField()
    patient_number = serializers.SerializerMethodField()

    class Meta:
        model = PatientSample
        fields = [
            'id',
            'patient_sample_code',
            'is_sample_collected',
            'specimen',
            'specimen_name',
            'lab_test_request',
            'process',
            'track_number',
            'patient_name',
            'patient_number',
            'is_archived',
            'is_disposed',
            'is_retested',
            'is_released',
            'collected_on',
            'consumables',
            'consumables_used',
        ]
        read_only_fields = [
            'patient_sample_code',
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Shared across every sample this serializer renders, so a list of
        # blood samples looks up the syringe's stock once, not once per row.
        self._availability_cache = {}

    def get_specimen_name(self, obj):
        return obj.specimen.name

    @staticmethod
    def _visit(obj):
        if not obj.process_id:
            return None
        try:
            return obj.process.attendanceprocess
        except ObjectDoesNotExist:
            return None

    def get_track_number(self, obj):
        visit = self._visit(obj)
        return visit.track_number if visit else ''

    def get_patient_name(self, obj):
        visit = self._visit(obj)
        return visit.patient.display_name if visit else ''

    def get_patient_number(self, obj):
        visit = self._visit(obj)
        return visit.patient_number if visit else ''

    def get_consumables(self, obj):
        """
        What the phlebotomist needs in hand to take this sample, and whether
        the lab actually has it.

        Read off the specimen, which is where the syringe and the tube are
        declared, so the screen lists exactly what confirming the collection
        will take out of stock.
        """
        return sample_consumable_rows(obj, self._availability_cache)

    def get_consumables_used(self, obj):
        """
        What the collection actually spent.

        Empty until the sample is collected, and empty forever on a retest,
        which reuses a sample somebody already drew.
        """
        return PatientSampleConsumableSerializer(
            obj.consumables_used.select_related('item'), many=True).data

    def get_is_archived(self, obj):
        return hasattr(obj, 'archive_record')

    def get_is_disposed(self, obj):
        from .models import DisposedSample
        return DisposedSample.objects.filter(patient_sample_code=obj.patient_sample_code).exists()

    def get_is_retested(self, obj):
        from .models import RetestSample
        return RetestSample.objects.filter(patient_sample_code=obj.patient_sample_code).exists()

    def get_is_released(self, obj):
        return hasattr(obj, 'release_record')


class SpecimenConsumableSerializer(serializers.ModelSerializer):
    """One line of what a draw for this specimen uses up."""
    item_name = serializers.ReadOnlyField(source='item.name')
    item_code = serializers.ReadOnlyField(source='item.item_code')
    units_of_measure = serializers.ReadOnlyField(source='item.units_of_measure')
    available_quantity = serializers.SerializerMethodField()

    class Meta:
        model = SpecimenConsumable
        fields = [
            'id',
            'specimen',
            'item',
            'item_name',
            'item_code',
            'units_of_measure',
            'quantity_per_collection',
            'is_required',
            'available_quantity',
        ]

    def get_available_quantity(self, obj):
        return _available_from_context(self.context, obj.item)

    def validate_item(self, value):
        # limit_choices_to only constrains forms, so the API has to check too.
        if value.category_one != 'Internal':
            raise serializers.ValidationError(
                f"'{value.name}' is a {value.category_one} item. Only internal "
                f"consumables -- syringes, tubes, gloves -- are used up collecting a sample."
            )
        if not value.is_stock_tracked:
            raise serializers.ValidationError(
                f"'{value.name}' holds no stock, so it cannot be deducted on collection.")
        return value

    def validate_quantity_per_collection(self, value):
        if value < 1:
            raise serializers.ValidationError("A collection uses at least one of these.")
        return value


class SpecimenSerializer(serializers.ModelSerializer):
    '''
    A specimen and the raw materials taking one costs.

    Declared here rather than on the test, because the syringe belongs to the
    draw: three panels off one blood sample still only use one.
    '''
    consumables = SpecimenConsumableSerializer(many=True, read_only=True)
    consumable_items = serializers.ListField(
        child=serializers.DictField(), write_only=True, required=False,
        help_text="Items required to collect this specimen: [{item: <id>, "
                  "quantity_per_collection: 1, is_required: true}]. Send [] to clear them.")

    class Meta:
        model = Specimen
        fields = ['id', 'name', 'max_archive_duration', 'consumables', 'consumable_items']

    def validate_consumable_items(self, rows):
        '''
        Normalise the posted rows to {item_id: defaults} and reject anything
        unusable here, so a bad payload is a 400 rather than an exception
        halfway through the save.
        '''
        wanted = {}
        for row in rows:
            item_id = row.get('item') or row.get('item_id') or row.get('id')
            if item_id in (None, ''):
                raise serializers.ValidationError("Each line needs an 'item' id.")
            try:
                item_id = int(item_id)
                quantity = int(row.get('quantity_per_collection') or 1)
            except (TypeError, ValueError):
                raise serializers.ValidationError(
                    "'item' and 'quantity_per_collection' must be whole numbers.")
            if quantity < 1:
                raise serializers.ValidationError("A collection uses at least one of these.")
            wanted[item_id] = {
                'quantity_per_collection': quantity,
                'is_required': bool(row.get('is_required', True)),
            }

        known = Item.objects.in_bulk(list(wanted))
        missing = set(wanted) - set(known)
        if missing:
            raise serializers.ValidationError(f"Unknown item id(s): {sorted(missing)}")
        for item in known.values():
            if item.category_one != 'Internal' or not item.is_stock_tracked:
                raise serializers.ValidationError(
                    f"{item.name} is not an internal consumable held in stock, so it "
                    f"cannot be used up collecting a sample.")
        return wanted

    def create(self, validated_data):
        wanted = validated_data.pop('consumable_items', None)
        specimen = super().create(validated_data)
        if wanted is not None:
            self._set_consumables(specimen, wanted)
        return specimen

    def update(self, instance, validated_data):
        wanted = validated_data.pop('consumable_items', None)
        specimen = super().update(instance, validated_data)
        if wanted is not None:
            self._set_consumables(specimen, wanted)
        return specimen

    @staticmethod
    def _set_consumables(specimen, wanted):
        '''Replace the list with exactly what was posted, so a dropped row drops.'''
        specimen.consumables.exclude(item_id__in=list(wanted)).delete()
        for item_id, defaults in wanted.items():
            SpecimenConsumable.objects.update_or_create(
                specimen=specimen, item_id=item_id, defaults=defaults)


def _available_quantity(item):
    from .utils import lab_department

    return stock_service.available_quantity(item, lab_department())


def _available_from_context(context, item):
    """Lab stock for item, from a list's bulk lookup when there is one."""
    cached = (context or {}).get('lab_available_stock')
    if cached is not None:
        return cached.get(item.id, 0)
    return _available_quantity(item)


def _profile_full_names():
    """Every profile's full_name, from one query instead of a walk per panel."""
    profiles = {pk: (name, parent_id) for pk, name, parent_id in
                LabTestProfile.objects.values_list('id', 'name', 'parent_id')}
    names = {}
    for pk in profiles:
        # Same walk as LabTestProfile.lineage, cycle guard included.
        chain, seen, node = [], set(), pk
        while node is not None and node in profiles and node not in seen:
            seen.add(node)
            chain.insert(0, profiles[node][0])
            node = profiles[node][1]
        names[pk] = " > ".join(chain)
    return names


class TestPanelReagentSerializer(serializers.ModelSerializer):
    test_panel_name = serializers.ReadOnlyField(source='test_panel.name')
    reagent_name = serializers.ReadOnlyField(source='reagent_item.name')
    reagent_code = serializers.ReadOnlyField(source='reagent_item.item_code')
    available_quantity = serializers.SerializerMethodField()

    class Meta:
        model = TestPanelReagent
        fields = [
            'id',
            'test_panel',
            'test_panel_name',
            'reagent_item',
            'reagent_name',
            'reagent_code',
            'units_consumed_per_run',
            'available_quantity',
        ]

    def get_available_quantity(self, obj):
        return _available_from_context(self.context, obj.reagent_item)

    def validate_reagent_item(self, value):
        # limit_choices_to only constrains forms, so the API has to check too.
        if value.category != 'LabReagent':
            raise serializers.ValidationError(
                f"'{value.name}' is a {value.category} item, not a Lab Reagent."
            )
        return value


class _PanelSalePriceField(serializers.DecimalField):
    """The panel's price, read from a list's bulk lookup when there is one."""

    def get_attribute(self, instance):
        prices = self.context.get('panel_prices')
        if prices is None:
            return super().get_attribute(instance)
        # Mirrors LabTestPanel.sale_price -> Item.current_sale_price.
        return prices.get(instance.item_id, 0) if instance.item_id else None


class LabTestPanelSerializer(serializers.ModelSerializer):
    '''
    The lab's finished product: what the test needs, and what it sells for.

    A panel is assembled from raw materials that are individually worthless to
    a patient -- a reagent, and the syringe its specimen is drawn with -- so
    this is where the reagents are declared and the only place in the lab a
    sale price is set.
    '''
    reference_values = serializers.SerializerMethodField()
    available_runs = serializers.SerializerMethodField()
    item_name = serializers.ReadOnlyField(source='item.name')
    test_profile_name = serializers.ReadOnlyField(source='test_profile.name')
    test_profile_full_name = serializers.SerializerMethodField()
    specimen_name = serializers.ReadOnlyField(source='specimen.name')
    unit_symbol = serializers.ReadOnlyField(source='units.symbol')
    missing_setup = serializers.ReadOnlyField()
    sale_price = _PanelSalePriceField(
        max_digits=12, decimal_places=2, required=False, allow_null=True,
        help_text="What the patient pays for this test. Opens a new effective-dated "
                  "price on the panel's billing item.")
    reagents = TestPanelReagentSerializer(
        source='reagent_links', many=True, read_only=True)
    reagent_items = serializers.ListField(
        child=serializers.DictField(), write_only=True, required=False,
        help_text="Reagents consumed per run: [{reagent_item: <item id>, "
                  "units_consumed_per_run: 1}]. Send [] to clear them.")
    collection_consumables = serializers.SerializerMethodField()

    class Meta:
        model = LabTestPanel
        fields = "__all__"
        # Left out, the panel gets a billing item made from its name.
        extra_kwargs = {'item': {'required': False}}

    def get_reference_values(self, obj):
        patient = self.context.get('patient')
        if patient:
            return obj.get_reference_values(patient)
        return None

    @staticmethod
    def bulk_context(panels):
        '''
        Everything a list of panels would otherwise look up one panel at a
        time -- prices, profile names, lab stock -- fetched once for the lot.
        Several queries per panel took the Test Panels page past 3 seconds.
        Pass the result in as serializer context; without it each field falls
        back to its own per-panel lookup.
        '''
        from django.db.models import prefetch_related_objects
        from inventory.models import ItemPrice

        from .utils import lab_department

        panels = list(panels)
        if not panels:
            return {}
        # Skips whatever the caller already prefetched.
        prefetch_related_objects(
            panels, 'item', 'units', 'specimen__consumables__item',
            'reference_values', 'reagent_links__reagent_item')

        stock_items = {}
        for panel in panels:
            for link in panel.reagent_links.all():
                stock_items[link.reagent_item_id] = link.reagent_item
            if panel.specimen_id:
                for row in panel.specimen.consumables.all():
                    stock_items[row.item_id] = row.item

        return {
            'panel_prices': ItemPrice.current_prices_for(
                panel.item_id for panel in panels if panel.item_id),
            'profile_full_names': _profile_full_names(),
            # lab_department() is only asked when there is stock to count,
            # as before: it raises if no stock location exists at all.
            'lab_available_stock': stock_service.available_quantities(
                stock_items.values(), lab_department()) if stock_items else {},
        }

    def get_test_profile_full_name(self, obj):
        if not obj.test_profile_id:
            return None
        names = self.context.get('profile_full_names')
        if names is not None and obj.test_profile_id in names:
            return names[obj.test_profile_id]
        return obj.test_profile.full_name

    def get_available_runs(self, obj):
        cached = self.context.get('lab_available_stock')
        if cached is None:
            return obj.available_runs()
        # LabTestPanel.available_runs, from the bulk stock lookup.
        links = obj.reagent_links.all()
        if not links:
            return 0
        min_runs = float('inf')
        for link in links:
            if link.units_consumed_per_run > 0:
                min_runs = min(min_runs, cached.get(link.reagent_item_id, 0) // link.units_consumed_per_run)
        return min_runs if min_runs != float('inf') else 0

    def get_collection_consumables(self, obj):
        '''
        The syringe and tube this panel's specimen is drawn with, shown so the
        person pricing the test can see the whole cost. Read-only: they belong
        to the specimen, and a second panel off the same draw adds none.
        '''
        if not obj.specimen_id:
            return []
        # .all() so a list's prefetch is used; the context carries its bulk stock.
        rows = obj.specimen.consumables.all()
        if 'consumables' not in getattr(obj.specimen, '_prefetched_objects_cache', {}):
            rows = rows.select_related('item')
        return SpecimenConsumableSerializer(rows, many=True, context=self.context).data

    def validate_reagent_items(self, rows):
        '''Normalise to {item_id: defaults}, rejecting anything that is not a reagent.'''
        wanted = {}
        for row in rows:
            item_id = row.get('reagent_item') or row.get('item') or row.get('id')
            if item_id in (None, ''):
                raise serializers.ValidationError("Each line needs a 'reagent_item' id.")
            try:
                item_id = int(item_id)
                units = int(row.get('units_consumed_per_run') or 1)
            except (TypeError, ValueError):
                raise serializers.ValidationError(
                    "'reagent_item' and 'units_consumed_per_run' must be whole numbers.")
            if units < 1:
                raise serializers.ValidationError("A run consumes at least one unit.")
            wanted[item_id] = {'units_consumed_per_run': units}

        known = Item.objects.in_bulk(list(wanted))
        missing = set(wanted) - set(known)
        if missing:
            raise serializers.ValidationError(f"Unknown item id(s): {sorted(missing)}")
        for item in known.values():
            if item.category != 'LabReagent':
                raise serializers.ValidationError(
                    f"'{item.name}' is a {item.category} item, not a Lab Reagent. "
                    f"Syringes and tubes belong on the specimen, not the panel.")
        return wanted

    def create(self, validated_data):
        sale_price = validated_data.pop('sale_price', None)
        reagent_items = validated_data.pop('reagent_items', None)
        with transaction.atomic():
            if not validated_data.get('item'):
                validated_data['item'] = self._new_billing_item(validated_data['name'])
            panel = super().create(validated_data)
            if reagent_items is not None:
                self._set_reagents(panel, reagent_items)
            self._apply_price(panel, sale_price)
        return panel

    @staticmethod
    def _new_billing_item(name):
        '''
        The catalogue entry a new panel's invoice lines point at, made from
        its name. The panel is the product, so nothing has to be set up in
        inventory before it can be sold.

        An unclaimed Lab Test item of the same name is reused rather than
        duplicated. One already billing for another panel is refused: two
        panels on one item would share a price and bill twice.
        '''
        item = _new_lab_billing_item(name, f'{name} test')
        if LabTestPanel.objects.filter(item=item).exists():
            raise serializers.ValidationError({
                'name': f"'{name}' already bills for another panel. Give this panel "
                        f"a different name, or pick its billing item."})
        return item

    def update(self, instance, validated_data):
        sale_price = validated_data.pop('sale_price', None)
        reagent_items = validated_data.pop('reagent_items', None)
        with transaction.atomic():
            panel = super().update(instance, validated_data)
            if reagent_items is not None:
                self._set_reagents(panel, reagent_items)
            self._apply_price(panel, sale_price)
        return panel

    def _apply_price(self, panel, sale_price):
        if sale_price is None or not panel.item_id:
            return
        request = self.context.get('request')
        user = getattr(request, 'user', None) if request else None
        panel.set_sale_price(
            sale_price,
            created_by=user if user and user.is_authenticated else None,
        )

    @staticmethod
    def _set_reagents(panel, wanted):
        '''Replace the panel's reagents with exactly what was posted.'''
        panel.reagent_links.exclude(reagent_item_id__in=list(wanted)).delete()
        for item_id, defaults in wanted.items():
            TestPanelReagent.objects.update_or_create(
                test_panel=panel, reagent_item_id=item_id, defaults=defaults)

    def to_representation(self, instance):
        data = super().to_representation(instance)
        # The raw value (a number in the JSON, not the field's string), taken
        # from a list's bulk lookup when there is one: instance.sale_price
        # costs a query per panel.
        data['sale_price'] = self.fields['sale_price'].get_attribute(instance)
        return data


def sample_consumable_rows(sample, availability_cache=None):
    """
    What taking this sample calls for, one row per consumable.

    Read off the specimen, not off the panels ordered against it: the syringe
    belongs to the draw, and three tests off one tube of blood are still one
    tube. These are the rows the collection screen lists before the draw and
    the rows the ledger is charged for when it is confirmed.

    Availability costs an aggregate pair per item, and a page of samples asks
    about the same handful of consumables over and over, so the caller can
    pass a cache to look each one up once.
    """
    cache = {} if availability_cache is None else availability_cache
    rows = []

    for link in sample.specimen.consumables.select_related('item'):
        item = link.item
        if item.id not in cache:
            cache[item.id] = _available_quantity(item)
        rows.append({
            # 'id' and 'item' are the keys the collection screen reads; one
            # row per consumable, so the item's own id serves as both.
            'id': item.id,
            'consumable': item.id,
            'item': item.id,
            'item_name': item.name,
            'item_code': item.item_code,
            'units_of_measure': item.units_of_measure,
            'quantity_per_collection': link.quantity_per_collection,
            'is_required': link.is_required,
            'available_quantity': cache[item.id],
        })

    return sorted(rows, key=lambda row: row['item_name'])


class PatientSampleConsumableSerializer(serializers.ModelSerializer):
    """What a collection actually spent, as recorded at the time."""
    item_name = serializers.ReadOnlyField(source='item.name')
    item_code = serializers.ReadOnlyField(source='item.item_code')
    units_of_measure = serializers.ReadOnlyField(source='item.units_of_measure')
    is_short = serializers.BooleanField(read_only=True)

    class Meta:
        model = PatientSampleConsumable
        fields = [
            'id',
            'item',
            'item_name',
            'item_code',
            'units_of_measure',
            'quantity',
            'quantity_required',
            'is_short',
            'recorded_on',
        ]


class LabTestInterpretationSerializer(serializers.ModelSerializer):
    test_profile_name = serializers.ReadOnlyField(source='test_profile.name')
    interpretation = RichTextField()

    def validate_interpretation(self, value):
        if not has_content(value):
            raise serializers.ValidationError("Interpretation text is required.")
        if len(value) > MAX_RICH_TEXT_LENGTH:
            raise serializers.ValidationError(
                "This interpretation is too large to save. Use smaller images, up to about 1.5 MB in total.")
        return value

    class Meta:
        model = LabTestInterpretation
        fields = [
            'id',
            'test_profile',
            'test_profile_name',
            'interpretation',
            'clinical_action',
            'requires_immediate_attention',
            'created_on',
            'updated_on',
        ]
        read_only_fields = ['created_on', 'updated_on']


class ReferenceValueSerializer(serializers.ModelSerializer):
    lab_test_panel_name = serializers.ReadOnlyField(source='lab_test_panel.name')

    class Meta:
        model = ReferenceValue
        fields = [
            'id',
            'lab_test_panel',
            'lab_test_panel_name',
            'sex',
            'age_min',
            'age_max',
            'ref_value_low',
            'ref_value_high',
        ]


class ReagentConsumptionLogSerializer(serializers.ModelSerializer):
    reagent_name = serializers.CharField(source='reagent_item.name', read_only=True)
    test_panel_name = serializers.CharField(source='test_panel.name', read_only=True)
    performed_by_name = serializers.SerializerMethodField()
    
    class Meta:
        model = ReagentConsumptionLog
        fields = [
            'id',
            'reagent_item',
            'reagent_name',
            'test_panel',
            'test_panel_name',
            'tests_consumed',
            'available_tests_before',
            'available_tests_after',
            'stock_movement_reference',
            'consumed_at',
            'patient_name',
            'performed_by',
            'performed_by_name'
        ]
        read_only_fields = ['consumed_at']
    
    def get_performed_by_name(self, obj):
        if obj.performed_by:
            return f"{obj.performed_by.first_name} {obj.performed_by.last_name}"
        return "N/A"


class LabSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = LabSettings
        fields = '__all__'


class ArchiveSerializer(serializers.ModelSerializer):
    class Meta:
        model = Archive
        fields = '__all__'


class ArchiveComponentSerializer(serializers.ModelSerializer):
    archive_name = serializers.ReadOnlyField(source='archive.name')

    class Meta:
        model = ArchiveComponent
        fields = '__all__'


class ArchiveSectionSerializer(serializers.ModelSerializer):
    component_name = serializers.ReadOnlyField(source='component.name')

    class Meta:
        model = ArchiveSection
        fields = '__all__'


class ArchiveRackSerializer(serializers.ModelSerializer):
    section_name = serializers.ReadOnlyField(source='section.name')

    class Meta:
        model = ArchiveRack
        fields = '__all__'


class ArchivePositionSerializer(serializers.ModelSerializer):
    rack_name = serializers.ReadOnlyField(source='rack.name')

    class Meta:
        model = ArchivePosition
        fields = '__all__'


class PatientSampleArchiveSerializer(serializers.ModelSerializer):
    patient_sample_code = serializers.ReadOnlyField(source='patient_sample.patient_sample_code')
    position_name = serializers.ReadOnlyField(source='position.name')
    created_by_name = serializers.ReadOnlyField(source='created_by.get_fullname')
    process_reference = serializers.ReadOnlyField(source='patient_sample.process.reference')
    attendance_process_id = serializers.ReadOnlyField(source='patient_sample.process.attendanceprocess.id')
    expiry_date = serializers.SerializerMethodField()
    status = serializers.SerializerMethodField()

    class Meta:
        model = PatientSampleArchive
        fields = '__all__'

    def get_expiry_date(self, obj):
        from datetime import timedelta
        specimen = obj.patient_sample.specimen
        if specimen and specimen.max_archive_duration and obj.archiving_date:
            return obj.archiving_date + timedelta(days=specimen.max_archive_duration)
        return None

    def get_status(self, obj):
        from django.utils import timezone
        expiry_date = self.get_expiry_date(obj)
        if expiry_date and timezone.now().date() > expiry_date:
            return 'Expired'
        return 'Not Expired'


    def validate(self, attrs):
        position = attrs.get('position')
        patient_sample = attrs.get('patient_sample')
        instance = getattr(self, 'instance', None)

        if position:
            # Check if position is already occupied by another archive
            existing_archive_pos = PatientSampleArchive.objects.filter(position=position)
            if instance:
                existing_archive_pos = existing_archive_pos.exclude(pk=instance.pk)
            if existing_archive_pos.exists():
                raise serializers.ValidationError({
                    "position": "This position is already occupied by another patient sample."
                })

        if patient_sample:
            # Check if this sample is already archived
            existing_archive_sample = PatientSampleArchive.objects.filter(patient_sample=patient_sample)
            if instance:
                existing_archive_sample = existing_archive_sample.exclude(pk=instance.pk)
            if existing_archive_sample.exists():
                raise serializers.ValidationError({
                    "patient_sample": "This patient sample has already been archived."
                })

        return attrs


class DisposedSampleSerializer(serializers.ModelSerializer):
    disposed_by_name = serializers.ReadOnlyField(source='disposed_by.get_fullname')

    class Meta:
        model = DisposedSample
        fields = '__all__'


class RetestSampleSerializer(serializers.ModelSerializer):
    retested_by_name = serializers.ReadOnlyField(source='retested_by.get_fullname')

    class Meta:
        model = RetestSample
        fields = '__all__'


class ReleasedSampleSerializer(serializers.ModelSerializer):
    released_by_name = serializers.ReadOnlyField(source='released_by.get_fullname')

    class Meta:
        model = ReleasedSample
        fields = '__all__'


class WalkInPatientSerializer(serializers.Serializer):
    """
    Just enough to register someone at the lab counter. A date of birth, or
    their age in years when that is all they give -- the date is then worked
    back from it and marked as an estimate.
    """
    first_name = serializers.CharField(max_length=40)
    second_name = serializers.CharField(max_length=40)
    gender = serializers.ChoiceField(choices=['M', 'F', 'O'])
    date_of_birth = serializers.DateField(required=False, allow_null=True)
    age_years = serializers.IntegerField(required=False, allow_null=True, min_value=0, max_value=130)
    phone = serializers.CharField(max_length=30, required=False, allow_blank=True)

    def validate(self, attrs):
        years = attrs.pop('age_years', None)
        if attrs.get('date_of_birth'):
            attrs['date_of_birth_estimated'] = False
        elif years is not None:
            attrs['date_of_birth'] = Patient.birth_date_for_age(years)
            attrs['date_of_birth_estimated'] = True
        else:
            raise serializers.ValidationError("Give a date of birth, or the age in years.")
        return attrs


class WalkInLabRequestSerializer(serializers.Serializer):
    """
    Input for laboratory.walk_in.create_walk_in_visit: who the patient is, who
    sent them, and which tests they want.
    """
    patient = serializers.PrimaryKeyRelatedField(
        queryset=Patient.objects.all(), required=False, allow_null=True)
    new_patient = WalkInPatientSerializer(required=False, allow_null=True)
    panels = serializers.PrimaryKeyRelatedField(
        queryset=LabTestPanel.objects.select_related('item'), many=True)
    profiles = serializers.PrimaryKeyRelatedField(
        queryset=LabTestProfile.objects.all(), many=True, required=False,
        help_text="The profiles picked, so a priced main profile is charged once.")
    referring_doctor = serializers.CharField(max_length=150, required=False, allow_blank=True)
    referring_facility = serializers.CharField(max_length=150, required=False, allow_blank=True)
    note = serializers.CharField(required=False, allow_blank=True)
    payment_mode = serializers.PrimaryKeyRelatedField(
        queryset=PaymentMode.objects.all(), required=False, allow_null=True)

    def validate_panels(self, panels):
        if not panels:
            raise serializers.ValidationError("Pick at least one test.")
        # The same test twice would bill the patient twice for one sample.
        # A panel with no price is billed at zero: many are only ever sold as
        # part of a profile, which is where their price sits.
        return check_whole_profiles(list({panel.id: panel for panel in panels}.values()))

    def validate(self, attrs):
        has_patient = attrs.get('patient') is not None
        has_new = bool(attrs.get('new_patient'))
        if has_patient == has_new:
            raise serializers.ValidationError(
                "Choose an existing patient or register a new one, not both.")
        return attrs


class ReferredPatientSerializer(WalkInPatientSerializer):
    """
    A patient as another facility's request form gives them. Often that is a
    name, age and sex -- but a viral load comes by CCC number and a trial
    sample by study ID, with no name at all. Everything here is optional; the
    entry then has to carry the facility's own reference for them.
    """
    first_name = serializers.CharField(max_length=40, required=False, allow_blank=True, default='')
    second_name = serializers.CharField(max_length=40, required=False, allow_blank=True, default='')
    gender = serializers.ChoiceField(choices=['M', 'F', 'O'], required=False, allow_null=True,
                                     allow_blank=True, default=None)

    def validate(self, attrs):
        if attrs.get('gender') == '':
            attrs['gender'] = None
        if attrs.get('date_of_birth') or attrs.get('age_years') is not None:
            return super().validate(attrs)
        attrs.pop('age_years', None)
        return attrs


class ReferredSampleEntrySerializer(serializers.Serializer):
    """One patient on another facility's request form."""
    patient = serializers.PrimaryKeyRelatedField(
        queryset=Patient.objects.all(), required=False, allow_null=True)
    new_patient = ReferredPatientSerializer(required=False, allow_null=True)
    external_reference = serializers.CharField(max_length=60, required=False, allow_blank=True)
    referring_doctor = serializers.CharField(max_length=150, required=False, allow_blank=True)
    panels = serializers.PrimaryKeyRelatedField(
        queryset=LabTestPanel.objects.select_related('item'), many=True)
    profiles = serializers.PrimaryKeyRelatedField(
        queryset=LabTestProfile.objects.all(), many=True, required=False)
    collected_at = serializers.DateTimeField(required=False, allow_null=True)
    collected_by = serializers.CharField(max_length=150, required=False, allow_blank=True)
    condition = serializers.ChoiceField(
        choices=PatientSample.Condition.choices, required=False, allow_blank=True)
    rejection_reason = serializers.CharField(max_length=255, required=False, allow_blank=True)

    validate_panels = WalkInLabRequestSerializer.validate_panels

    def validate(self, attrs):
        has_patient = attrs.get('patient') is not None
        has_new = bool(attrs.get('new_patient'))
        if has_patient == has_new:
            raise serializers.ValidationError(
                "Pick the patient, or give their details from the form -- not both.")
        new = attrs.get('new_patient') or {}
        if has_new and not (new.get('first_name') or new.get('second_name')) \
                and not (attrs.get('external_reference') or '').strip():
            # Without a name or the facility's number there is nothing to put
            # on the tube, the report or the next sample for them.
            raise serializers.ValidationError({'external_reference':
                "A sample sent without a name needs the facility's reference for it "
                "(their patient, CCC or study number)."})
        if attrs.get('collected_at') and attrs['collected_at'] > timezone.now():
            raise serializers.ValidationError({'collected_at': "That is in the future."})
        return attrs


class ReceiveConsignmentSerializer(serializers.Serializer):
    """Input for laboratory.referrals.receive_consignment."""
    facility = serializers.PrimaryKeyRelatedField(
        queryset=InsuranceCompany.objects.filter(account_type=InsuranceCompany.AccountType.FACILITY))
    received_at = serializers.DateTimeField(required=False, allow_null=True)
    courier = serializers.CharField(max_length=150, required=False, allow_blank=True)
    note = serializers.CharField(required=False, allow_blank=True)
    request_form = serializers.FileField(required=False, allow_null=True)
    entries = ReferredSampleEntrySerializer(many=True)

    def validate_entries(self, entries):
        if not entries:
            raise serializers.ValidationError("Add at least one patient from the request form.")
        return entries


class SampleConsignmentSerializer(serializers.ModelSerializer):
    facility_name = serializers.CharField(source='facility.name', read_only=True)
    received_by_name = serializers.SerializerMethodField()
    patients = serializers.SerializerMethodField()

    class Meta:
        model = SampleConsignment
        fields = ['id', 'reference', 'facility', 'facility_name', 'received_at', 'received_by_name',
                  'courier', 'note', 'request_form', 'patients']

    def get_received_by_name(self, obj):
        user = obj.received_by
        return f"{user.first_name} {user.last_name}".strip() if user else ''

    def get_patients(self, obj):
        rows = {}
        for request in obj.requests.select_related('process__attendanceprocess__patient', 'test_profile'):
            # A request whose visit is gone (or never got one) has no patient
            # to show; one bad row must not take down the whole list.
            visit = getattr(request.process, 'attendanceprocess', None) if request.process else None
            if visit is None:
                continue
            row = rows.setdefault(visit.id, {
                'visit_id': visit.id,
                'track_number': visit.track_number,
                'patient_name': visit.patient.display_name,
                'patient_number': visit.patient.unique_id,
                'external_reference': request.external_reference,
                'tests': [],
                'rejected': False,
                'rejection_reason': '',
            })
            row['tests'] += [panel.test_panel.name for panel in request.labtestrequestpanel_set.all()]
            sample = request.process.patientsample_set.first()
            if sample:
                row['rejected'] = sample.rejected
                row['rejection_reason'] = sample.rejection_reason
                row['condition'] = sample.get_condition_display()
        return list(rows.values())
