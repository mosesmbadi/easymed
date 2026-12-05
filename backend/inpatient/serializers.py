from django.contrib.auth import get_user_model
from rest_framework import serializers
from django.core.exceptions import ObjectDoesNotExist


from patient.serializers import ReferralSerializer
from patient.models import AttendanceProcess
from .models import (Bed, PatientAdmission, PatientDischarge, Schedule, ScheduledDrug, ScheduledLabTest, Ward,
                    WardNurseAssignment, InPatientTriage)
from .celery_tasks import set_bed_status_occupied


User = get_user_model()


class PatientAdmissionSerializer(serializers.ModelSerializer):
    ward = serializers.PrimaryKeyRelatedField(queryset=Ward.objects.all(), required=False, allow_null=True)
    bed = serializers.PrimaryKeyRelatedField(queryset=Bed.objects.all(), required=False, allow_null=True)
    attendance_process = serializers.PrimaryKeyRelatedField(queryset=AttendanceProcess.objects.all(), required=False, allow_null=True)

    patient_first_name = serializers.CharField(
        source="patient.first_name", read_only=True
    )
    patient_second_name = serializers.CharField(
        source="patient.second_name", read_only=True
    )
    patient_age = serializers.IntegerField(source="patient.age", read_only=True)
    patient_gender = serializers.CharField(source="patient.gender", read_only=True)
    admission_id = serializers.CharField(read_only=True)
    admitted_by_name = serializers.CharField(
        source="admitted_by.get_fullname", read_only=True
    )
    discharged = serializers.SerializerMethodField()
    def get_discharged(self, obj):
        try:
            return obj.discharge.discharge_types
        except ObjectDoesNotExist:
            return 'Pending'

    class Meta:
        model = PatientAdmission
        fields = [
            "id", "admission_id", "patient",
            "patient_first_name", "patient_second_name",
            "patient_age", "patient_gender", "ward", "bed",
            "reason_for_admission", "admitted_by_name", "admitted_at", "attendance_process", "discharged"
        ]

    def to_representation(self, instance):
        data = super().to_representation(instance)
        # Only add extra fields if instance is a model (not an OrderedDict)
        from django.db.models import Model
        if isinstance(instance, Model):
            data["ward"] = getattr(instance.ward, "name", None)
            data["bed"] = getattr(instance.bed, "bed_number", None)
            data["bed_status"] = getattr(instance.bed, "status", None)
        return data


    def validate(self, attrs):
        # For update, get the current instance
        instance = getattr(self, 'instance', None)

        # An inpatient always has a ward and a bed: required on admission,
        # and an update may change them but not clear them.
        if instance is None:
            for field in ("ward", "bed"):
                if not attrs.get(field):
                    raise serializers.ValidationError(
                        {field: f"A {field} is required to admit a patient."}
                    )
            patient = attrs.get("patient")
            if patient and PatientAdmission.objects.filter(
                patient=patient, discharge__isnull=True,
                ward__isnull=False, bed__isnull=False,
            ).exists():
                raise serializers.ValidationError(
                    {"patient": "This patient is already admitted. Discharge them first."}
                )
        else:
            for field in ("ward", "bed"):
                if field in attrs and not attrs[field]:
                    raise serializers.ValidationError(
                        {field: f"An admitted patient must keep a {field}."}
                    )

        bed = attrs.get("bed")
        ward = attrs.get("ward", getattr(instance, "ward", None))

        if bed:
            # Check if the bed is already assigned to another active admission
            existing_admission = PatientAdmission.objects.filter(
                bed=bed, discharge__isnull=True
            )
            if instance:
                existing_admission = existing_admission.exclude(pk=instance.pk)
            if existing_admission.exists():
                raise serializers.ValidationError(
                    {"bed": "This bed is already occupied."}
                )
            if bed.status != "available":
                raise serializers.ValidationError(
                    {"bed": "This bed is already occupied."}
                )
            if ward and bed.ward != ward:
                raise serializers.ValidationError(
                    {"bed": "The bed does not belong to the selected ward."}
                )
        return attrs

    def save(self, **kwargs):
        instance = super().save(**kwargs)
        if instance.bed:
            set_bed_status_occupied.delay(instance.bed.id)
        return instance    


class WardSerializer(serializers.ModelSerializer):
    class Meta:
        model = Ward
        fields = [
            "id",
            "name",
            "capacity",
            "ward_type",
            "gender",
            "created_at",
            "admissions",
        ]

        read_only_fields = ["created_at", "id"]

    
class InPatientTriageSerializer(serializers.ModelSerializer):
    patient_admission = serializers.PrimaryKeyRelatedField(queryset=PatientAdmission.objects.all())
    attendance_id = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = InPatientTriage
        fields = [
            'id', 'created_by', 'date_created', 'temperature', 'height', 'weight', 'pulse',
            'diastolic', 'systolic', 'spo2', 'bmi', 'fee', 'notes', 'patient_admission', 'attendance_id'
        ]

    def get_attendance_id(self, obj):
        # Return the related PatientAdmission's attendance_process id
        if obj.patient_admission and hasattr(obj.patient_admission, 'attendance_process'):
            return getattr(obj.patient_admission.attendance_process, 'id', None)
        return None


class BedSerializer(serializers.ModelSerializer):
    ward = serializers.SerializerMethodField()
    current_occupant = serializers.SerializerMethodField()

    class Meta:
        model = Bed
        fields = ['id', 'bed_number', 'status', 'bed_type', 'ward', 'current_occupant']

    def get_ward(self, instance):
        return {
            'id': instance.ward.id,
            'name': instance.ward.name
        }

    def get_current_occupant(self, instance):
        admission = PatientAdmission.objects.filter(bed=instance, discharge__isnull=True).first()
        if admission:
            return PatientAdmissionSerializer(admission).data
        return None

class PatientDischargeSerializer(serializers.ModelSerializer):
    discharged_by_name = serializers.CharField(source="discharged_by.get_fullname", read_only=True)
    attendance_process = serializers.CharField(source="referral.attendance_process.id", read_only=True)
    admission = serializers.PrimaryKeyRelatedField(
        queryset=PatientAdmission.objects.all(),
        write_only=True,
        required=False  # Make optional since set via context
    )
    admission_id = serializers.CharField(source="admission.admission_id", read_only=True)
    referral_data = ReferralSerializer(required=False, allow_null=True)

    class Meta:
        model = PatientDischarge
        fields = [
            'id', 'admission', 'admission_id', 'discharge_types',
            'discharged_by_name', 'discharge_notes', 'referral',
            'referral_data', 'discharged_at', 'attendance_process'
        ]
        read_only_fields = ['discharged_by', 'discharged_at', 'referral', 'discharged_by_name', 'admission_id', 'attendance_process']

    def validate(self, data):
        discharge_types = data.get('discharge_types')
        referral_data = data.get('referral_data')

        if discharge_types == 'referral' and not referral_data:
            raise serializers.ValidationError("Referral details are required for external referral discharge.")
        if discharge_types != 'referral' and referral_data:
            raise serializers.ValidationError("Referral details should only be set for referral discharge.")
        return data
        
    def create(self, validated_data):
        referral_data = validated_data.pop('referral_data', None)
        discharge_types = validated_data.get('discharge_types')

        # Set admission from context
        admission = self.context.get('admission')
        if not admission:
            raise serializers.ValidationError("Admission is required.")
        validated_data['admission'] = admission

        # Set discharged_by to the requesting user
        validated_data['discharged_by'] = self.context['request'].user
       

        # Create Referral instance for referral discharge
        if discharge_types == 'referral':
            # Create a copy of referral_data to modify
            referral_data_to_save = referral_data.copy()

            # Assign primary keys from objects to the data
            if referral_data_to_save.get('patient'):
                referral_data_to_save['patient'] = referral_data_to_save['patient'].pk

            if referral_data_to_save.get('attendance_process'):
                referral_data_to_save['attendance_process'] = referral_data_to_save['attendance_process'].pk

            if referral_data_to_save.get('referred_by'):
                referral_data_to_save['referred_by'] = referral_data_to_save['referred_by'].pk

            referral_serializer = ReferralSerializer(data=referral_data_to_save)
            referral_serializer.is_valid(raise_exception=True)
            
            # The referred_by_id is already correctly handled by the `save` method
            referral = referral_serializer.save(referred_by=self.context['request'].user)
            
            validated_data['referral'] = referral

            # referral_serializer = ReferralSerializer(data=referral_data)
            # pdb.set_trace()
            # referral_serializer.is_valid(raise_exception=True)
            # referral = referral_serializer.save(referred_by_id=self.context['request'].user.id)
            # validated_data['referral'] = referral
        return super().create(validated_data)

        
class WardNurseAssignmentSerializer(serializers.ModelSerializer):
    ward = serializers.PrimaryKeyRelatedField(queryset=Ward.objects.all())
    nurse = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(role="nurse")
    )
    assigned_by = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(role="senior_nurse"),
        default=serializers.CurrentUserDefault(),
    )

    class Meta:
        model = WardNurseAssignment
        fields = ["id", "ward", "nurse", "assigned_by", "assigned_at"]
        read_only_fields = ["assigned_at"]

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["ward"] = instance.ward.name
        data["ward_id"] = instance.ward.pk
        data["nurse"] = instance.nurse.get_fullname()
        data["nurse_id"] = instance.nurse.pk
        data["assigned_by"] = instance.assigned_by.get_fullname()
        return data

class WardSerializer(serializers.ModelSerializer):
    admissions = serializers.SerializerMethodField()
    nurse_assignments = WardNurseAssignmentSerializer(many=True, read_only=True)
    class Meta:
        model = Ward
        fields = [
            'id', 
            'name', 
            'capacity', 
            'ward_type', 
            'gender',
            'created_at', 
            'admissions', 
            'nurse_assignments'
        ]

        read_only_fields = ['created_at', 'id']

    def get_admissions(self, instance):
        active_admissions = instance.admissions.filter(discharge__isnull=True)
        return PatientAdmissionSerializer(active_admissions, many=True).data


class ScheduledDrugSerializer(serializers.ModelSerializer):
    prescription_schedule = serializers.PrimaryKeyRelatedField(read_only=True)
    drug_name = serializers.CharField(source='prescribed_drug.item.name', read_only=True)
    frequency = serializers.CharField(source='prescribed_drug.frequency', read_only=True)
    dosage = serializers.CharField(source='prescribed_drug.dosage', read_only=True)
    duration = serializers.CharField(source='prescribed_drug.duration', read_only=True)
    note = serializers.CharField(source='prescribed_drug.note', read_only=True)

    class Meta:
        model = ScheduledDrug
        fields = '__all__'

class ScheduledLabTestSerializer(serializers.ModelSerializer):
    schedule = serializers.PrimaryKeyRelatedField(read_only=True)
    test_profile_name = serializers.SerializerMethodField(read_only=True)

    def get_test_profile_name(self, obj):
        if getattr(obj, 'lab_test_request', None) and getattr(obj.lab_test_request, 'test_profile', None):
            return obj.lab_test_request.test_profile.name
        if getattr(obj, 'lab_test_profile', None):
            return obj.lab_test_profile.name
        return None
    
    class Meta:
        model = ScheduledLabTest
        fields = '__all__'

class ScheduleSerializer(serializers.Serializer):
    scheduled_drugs = serializers.SerializerMethodField()
    scheduled_lab_tests = serializers.SerializerMethodField()

    class Meta:
        model = Schedule
        fields = '__all__'

    def get_scheduled_drugs(self, obj):
        schedules = obj.prescription_schedule.all()
        return ScheduledDrugSerializer(schedules, many=True).data

    def get_scheduled_lab_tests(self, obj):
        schedules = obj.scheduled_lab_tests.all()
        return ScheduledLabTestSerializer(schedules, many=True).data



