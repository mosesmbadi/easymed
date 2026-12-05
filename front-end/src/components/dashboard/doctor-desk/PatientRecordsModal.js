import React, { useEffect, useMemo, useState } from "react";
import Dialog from "@mui/material/Dialog";
import DialogContent from "@mui/material/DialogContent";
import { DialogTitle, CircularProgress } from "@mui/material";
import { format } from "date-fns";
import { useSelector } from "react-redux";
import { useAuth } from "@/assets/hooks/use-auth";
import { fetchPatientRecords } from "@/redux/service/patients";

const TITLES = {
  notes: "Clinical Notes",
  referrals: "Referrals",
  prescriptions: "Prescriptions",
};

const dayKey = (date) => format(new Date(date), "yyyy-MM-dd");
const dayLabel = (key) => format(new Date(`${key}T00:00:00`), "EEE, dd MMM yyyy");
const timeLabel = (date) => format(new Date(date), "HH:mm");

const Field = ({ label, value }) => (
  value ? (
    <div className="text-sm">
      <span className="font-semibold">{label}: </span>
      <span className="whitespace-pre-wrap">{value}</span>
    </div>
  ) : null
);

const VisitTag = ({ record }) => (
  <div className="flex items-center gap-2 text-xs text-gray-500">
    <span>{timeLabel(record.date)}</span>
    {record.track_number && <span>· Visit {record.track_number}</span>}
    <span className={`px-2 rounded-full ${record.inpatient ? "bg-orange text-white" : "bg-background"}`}>
      {record.inpatient ? "Inpatient" : "Outpatient"}
    </span>
  </div>
);

const NoteDetail = ({ record }) => (
  <>
    <VisitTag record={record} />
    <Field label="Doctor" value={record.doctor} />
    <Field label="Signs and symptoms" value={record.signs_and_symptoms} />
    <Field label="Diagnosis" value={record.diagnosis} />
    <Field label="Doctor's note" value={record.doctors_note} />
  </>
);

const ReferralDetail = ({ record }) => (
  <>
    <VisitTag record={record} />
    <Field label="Referred by" value={record.referred_by} />
    <Field label="Type" value={record.type} />
    <Field label="Service" value={record.service} />
    <Field label="Referred to (doctor)" value={record.referred_doctor} />
    <Field label="Preferred provider" value={record.preferred_provider} />
    <Field label="Provider email" value={record.provider_email_contact} />
    <Field label="Note" value={record.note} />
  </>
);

const PrescriptionDetail = ({ record }) => (
  <>
    <VisitTag record={record} />
    <Field label="Prescribed by" value={record.prescribed_by} />
    <table className="w-full text-sm mt-1">
      <thead>
        <tr className="text-left border-b border-gray">
          <th className="py-1">Drug</th>
          <th>Dosage</th>
          <th>Frequency</th>
          <th>Duration</th>
          <th>Qty</th>
          <th>Status</th>
        </tr>
      </thead>
      <tbody>
        {record.drugs.map((drug) => (
          <tr key={drug.id} className="border-b border-gray align-top">
            <td className="py-1">
              {drug.item_name}
              {drug.note && <div className="text-xs text-gray-500">{drug.note}</div>}
            </td>
            <td>{drug.dosage}</td>
            <td>{drug.frequency}</td>
            <td>{drug.duration}</td>
            <td>{drug.quantity}</td>
            <td>{drug.is_dispensed ? "Dispensed" : "Not dispensed"}</td>
          </tr>
        ))}
      </tbody>
    </table>
  </>
);

const DETAIL = {
  notes: NoteDetail,
  referrals: ReferralDetail,
  prescriptions: PrescriptionDetail,
};

/**
 * A patient's past records of one kind, from every visit (outpatient and
 * inpatient): the dates on the left, and the records of the picked date on
 * the right.
 */
const PatientRecordsModal = ({ open, setOpen, patientId, kind }) => {
  const auth = useAuth();
  const { patients } = useSelector((store) => store.patient);
  const patient = patients.find((p) => p.id === patientId);
  const [records, setRecords] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [selectedDay, setSelectedDay] = useState(null);

  useEffect(() => {
    if (!auth || !patientId) return;
    setLoading(true);
    setError("");
    fetchPatientRecords(auth, patientId, kind)
      .then((data) => setRecords(Array.isArray(data) ? data : []))
      .catch((err) => setError(typeof err === "string" ? err : "Could not load records."))
      .finally(() => setLoading(false));
  }, [auth, patientId, kind]);

  // Records grouped by day, newest day first (the API sends newest first).
  const days = useMemo(() => {
    const groups = new Map();
    records.forEach((record) => {
      const key = dayKey(record.date);
      if (!groups.has(key)) groups.set(key, []);
      groups.get(key).push(record);
    });
    return Array.from(groups.entries());
  }, [records]);

  useEffect(() => {
    setSelectedDay(days.length ? days[0][0] : null);
  }, [days]);

  const Detail = DETAIL[kind];
  const selected = days.find(([key]) => key === selectedDay)?.[1] || [];

  return (
    <Dialog fullWidth maxWidth="md" open={open} onClose={() => setOpen(false)}>
      <DialogTitle>
        <div className="flex justify-between items-center">
          <p>{TITLES[kind]}</p>
          {patient && (
            <p className="text-sm">{`${patient.first_name} ${patient.second_name}`}</p>
          )}
        </div>
      </DialogTitle>
      <DialogContent>
        {loading ? (
          <div className="flex justify-center py-8"><CircularProgress size={28} /></div>
        ) : error ? (
          <p className="text-warning text-sm py-4">{error}</p>
        ) : days.length === 0 ? (
          <p className="text-sm py-4">No {TITLES[kind].toLowerCase()} recorded for this patient yet.</p>
        ) : (
          <div className="flex gap-4 min-h-[300px]">
            <ul className="w-1/3 border-r border-gray pr-2 space-y-1 max-h-[60vh] overflow-y-auto">
              {days.map(([key, items]) => (
                <li key={key}>
                  <button
                    type="button"
                    onClick={() => setSelectedDay(key)}
                    className={`w-full text-left text-sm px-3 py-2 rounded ${
                      key === selectedDay ? "bg-primary text-white" : "hover:bg-background"
                    }`}
                  >
                    {dayLabel(key)}
                    <span className="float-right text-xs opacity-80">{items.length}</span>
                  </button>
                </li>
              ))}
            </ul>
            <div className="w-2/3 space-y-4 max-h-[60vh] overflow-y-auto">
              {selected.map((record) => (
                <div key={record.id} className="border border-gray rounded p-3 space-y-1">
                  <Detail record={record} />
                </div>
              ))}
            </div>
          </div>
        )}
      </DialogContent>
    </Dialog>
  );
};

export default PatientRecordsModal;
