import React, { useEffect, useState } from "react";
import dynamic from "next/dynamic";
import {
  Column, Paging, Pager,
  HeaderFilter, Scrolling,
} from "devextreme-react/data-grid";
import { Chip } from "@mui/material";
import CmtDropdownMenu from "@/assets/DropdownMenu";
import { LuMoreHorizontal } from "react-icons/lu";
import ReferPatientModal from "../patient/refer-patient-modal";
import ConsultPatientModal from "./consult-modal";
import PrescribePatientModal from "./prescribe-patient-modal";
import { BiTransferAlt } from "react-icons/bi";
import { FaBed, FaRobot, FaExclamationTriangle, FaFlask, FaHistory } from "react-icons/fa";
import { MdOutlineContactSupport } from "react-icons/md";
import { useDispatch, useSelector } from "react-redux";
import { getAllPatients, getAllProcesses } from "@/redux/features/patients";
import { useAuth } from "@/assets/hooks/use-auth";
import { BiSupport } from 'react-icons/bi'
import { GiMedicinePills } from 'react-icons/gi'
import { useRouter } from "next/router";
import LabModal from "./lab-modal";
import ViewAddedResults from "./ViewAddedResults";
import ApproveResults from "../laboratory/add-result/ApproveResults";
import ProcessFilter from "@/components/common/process/ProcessFilter";
import ProcessesTruncatedNotice from '@/components/common/process/ProcessesTruncatedNotice';
import TodayOnlyToggle, { visitedOn } from '@/components/common/process/TodayOnlyToggle';
import AdmitModal from "./admit-modal";
import AITriageModal from "./ai-triage-modal";
import PatientRecordsModal from "./PatientRecordsModal";

const DataGrid = dynamic(() => import("devextreme-react/data-grid"), {
  ssr: false,
});

const allowedPageSizes = [5, 10, 'all'];

// Each record kind has an add action and a view action; the view shows the
// patient's records from every visit, grouped by date.
const VIEW_RECORDS = {
  "view referrals": "referrals",
  "view notes": "notes",
  "view prescriptions": "prescriptions",
};

const getActions = () => {
  let actions = [
    {
      action: "refer",
      label: "Refer Patient",
      icon: <BiTransferAlt className="text-card text-xl mx-2" />,
    },
    {
      action: "view referrals",
      label: "View Referrals",
      icon: <FaHistory className="text-card text-xl mx-2" />,
      divider: true,
    },
    {
      action: "consult",
      label: "Add Clinical Notes",
      icon: <BiSupport className="text-card text-xl mx-2" />,
    },
    {
      action: "view notes",
      label: "View Clinical Notes",
      icon: <FaHistory className="text-card text-xl mx-2" />,
      divider: true,
    },
    {
      action: "prescribe",
      label: "Prescribe",
      icon: <GiMedicinePills className="text-card text-xl mx-2" />,
    },
    {
      action: "view prescriptions",
      label: "View Prescriptions",
      icon: <FaHistory className="text-card text-xl mx-2" />,
      divider: true,
    },
    {
      action: "admit",
      label: "Admit",
      icon: <FaBed className="text-card text-xl mx-2" />,
    },
    {
      action: "send to lab",
      label: "Send To Lab",
      icon: <MdOutlineContactSupport className="text-card text-xl mx-2" />,
    },
    {
      action: "results",
      label: "View results",
      icon: <MdOutlineContactSupport className="text-card text-xl mx-2" />,
    },
  ];

  return actions;
};

const DoctorPatientDataGrid = () => {
  const [searchQuery, setSearchQuery] = React.useState("");
  const [selectedRecords, setSelectedRecords] = useState([]);
  const [selectedRowData, setSelectedRowData] = React.useState({});
  const [open, setOpen] = useState(false);
  const [resultOpen, setResultOpen] = useState(false)
  const [consultOpen, setConsultOpen] = useState(false);
  const [prescribeOpen, setPrescribeOpen] = useState(false);
  const [labOpen, setLabOpen] = useState(false);
  const [admitOpen, setAdmitOpen] = useState(false);
  const [aiTriageOpen, setAiTriageOpen] = useState(false);
  const [recordsKind, setRecordsKind] = useState(null);
  const userActions = getActions();
  const dispatch = useDispatch();
  const auth = useAuth();
  const router = useRouter();
  const [showPageSizeSelector, setShowPageSizeSelector] = useState(true);
  const [showInfo, setShowInfo] = useState(true);
  const [showNavButtons, setShowNavButtons] = useState(true);
  const { processes, patients } = useSelector((store) => store.patient)
  const [processFilter, setProcessFilter] = useState({ track: 'doctor', search: "" });
  const actionsWhenOnDoctorTrack = userActions;
  const actionsWhenOnResultedTrack = userActions.filter((action) => action.action !== "send to lab");
  const [selectedSearchFilter, setSelectedSearchFilter] = useState({ label: "", value: "" })

  const items = [
    { label: "None", value: "" },
    { label: "Patient First Name", value: "patient__first_name" },
    { label: "Patient Second Name", value: "patient__second_name" },
    { label: "Patient Id", value: "patient_number" },
    // {label: "Track Number", value: "track_number"},
    { label: "Doctor First Name", value: "doctor__first_name" },
    { label: "Doctor Last Name", value: "doctor__last_name" },
    // {label: "Lab Tech First Name", value: "lab_tech__first_name"},
    // {label: "Lab Tech Last Name", value: "lab_tech__last_name"},
    // {label: "Pharmacist First Name", value: "pharmacist__first_name"},
    // {label: "Pharmacist Last Name", value: "pharmacist__last_name"},
    { label: "Reason", value: "reason" },
    // {label: "Diagnosis", value: "clinical_note__diagnosis"},
    // {label: "Doctors Notes", value: "clinical_note__doctors_note"},
    // {label: "Signs And Symptoms", value: "clinical_note__signs_and_symptoms"},
    // {label: "Test Profile Name", value: "process_test_req__attendace_test_requests__test_profile__name"},
    // {label: "Prescribed Drug Name", value: "prescription__attendance_prescribed_drugs__item__name"},
  ]


  const doctorsSchedules = processes.filter((process) => process.track.includes(processFilter.track))

  const patientNameRender = (cellData) => {
    const patient = patients.find((patient) => patient.id === cellData.data.patient);
    const hasCriticalTriage = cellData.data.has_critical_triage;
    const hasApprovedLabResults = cellData.data.has_approved_lab_results;
    return (
      <div className="flex items-center gap-2">
        <span>{patient ? `${patient.first_name} ${patient.second_name}` : ""}</span>
        {hasCriticalTriage && (
          <FaExclamationTriangle className="text-warning text-sm" title="Critical Triage Values Detected" />
        )}
        {hasApprovedLabResults && (
          <FaFlask className="text-success text-sm" title="Approved Lab Results Available" />
        )}
      </div>
    );
  }

  useEffect(() => {
    if (auth) {
      dispatch(getAllPatients(auth));
    }
  }, [auth]);

  // Not async: the dropdown swaps in whatever this returns, so a Promise
  // would blank the menu item.
  const onMenuClick = (menu, data) => {
    if (VIEW_RECORDS[menu.action]) {
      setSelectedRowData(data);
      setRecordsKind(VIEW_RECORDS[menu.action]);
    } else if (menu.action === "refer") {
      setSelectedRowData(data);
      setOpen(true);
    } else if (menu.action === "consult") {
      setSelectedRowData(data);
      setConsultOpen(true);
    } else if (menu.action === "prescribe") {
      router.push(`/dashboard/doctor-desk/${data.id}/${data.prescription}`);
    } else if (menu.action === "send to lab") {
      setSelectedRowData(data);
      setLabOpen(true);
    } else if (menu.action === "results") {
      setSelectedRowData(data);
      setResultOpen(true);
    } else if (menu.action === "admit") {
      setSelectedRowData(data);
      setAdmitOpen(true);
    }
  };

  const handleAITriageClick = (data) => {
    setSelectedRowData(data);
    setAiTriageOpen(true);
  };

  const robotIconFunc = ({ data }) => {
    return (
      <div className="flex justify-center">
        <FaRobot
          className="cursor-pointer text-purple-600 hover:text-purple-800 text-xl transition-colors duration-200"
          onClick={() => handleAITriageClick(data)}
          title="AI Triage Analysis"
        />
      </div>
    );
  };

  const actionsFunc = ({ data }) => {
    return (
      <>
        <CmtDropdownMenu
          sx={{ cursor: "pointer" }}
          items={processFilter.track === 'lab' ? actionsWhenOnResultedTrack : actionsWhenOnDoctorTrack}
          onItemClick={(menu) => onMenuClick(menu, data)}
          TriggerComponent={
            <LuMoreHorizontal className="cursor-pointer text-xl" />
          }
        />
      </>
    );
  };

  const onSelectionChanged = (props) => {
    const { selectedRowKeys } = props;
    setSelectedRecords(selectedRowKeys);
  };

  // Opens on today's visits; a search looks through every day.
  const [todayOnly, setTodayOnly] = useState(true);

  const loadProcesses = () => dispatch(getAllProcesses(
    auth, null,
    { ...processFilter, visited_on: visitedOn(todayOnly, processFilter.search) },
    selectedSearchFilter));

  useEffect(() => {
    if (!auth) return;
    // Debounced: the backend filters by track and search, so reload when
    // either changes (500ms after the last keystroke).
    const timerId = setTimeout(loadProcesses, 500);
    return () => {
      clearTimeout(timerId);
    };
  }, [auth, processFilter.search, processFilter.track, selectedSearchFilter?.value, todayOnly]);

  return (
    <section>
      <ProcessFilter
        selectedFilter={processFilter}
        setProcessFilter={setProcessFilter}
        selectedSearchFilter={selectedSearchFilter}
        setSelectedSearchFilter={setSelectedSearchFilter}
        items={items}
      />
      <div className="mb-2">
        <TodayOnlyToggle todayOnly={todayOnly} setTodayOnly={setTodayOnly} searching={!!processFilter.search} />
      </div>
      <ProcessesTruncatedNotice />
      <DataGrid
        dataSource={doctorsSchedules}
        allowColumnReordering={true}
        rowAlternationEnabled={true}
        onSelectionChanged={onSelectionChanged}
        selectedRowKeys={selectedRecords}
        showBorders={true}
        remoteOperations={true}
        showColumnLines={true}
        showRowLines={true}
        wordWrapEnabled={true}
        allowPaging={true}
        className="shadow-xl w-full"
      // height={"70vh"}
      >
        <HeaderFilter visible={true} />
        <Scrolling rowRenderingMode='virtual'></Scrolling>
        <Paging defaultPageSize={10} />
        <Pager
          visible={true}
          allowedPageSizes={allowedPageSizes}
          showPageSizeSelector={showPageSizeSelector}
          showInfo={showInfo}
          showNavigationButtons={showNavButtons}
        />
        <Column
          dataField="patient_number"
          caption="PId"
          allowFiltering={true}
          allowSearch={true}
        />
        <Column
          dataField="assigned_doctor"
          caption="Assigned Doctor"
          allowFiltering={true}
          allowSearch={true}
        />
        <Column
          dataField="patient_name"
          caption="Patient Name"
          allowFiltering={true}
          allowSearch={true}
          cellRender={patientNameRender}
        />
        <Column dataField="reason" caption="Reason" width={200} />
        <Column
          dataField=""
          caption="AI"
          width={60}
          cellRender={robotIconFunc}
          allowFiltering={false}
          allowSearch={false}
        />
        <Column
          dataField=""
          caption="Action"
          cellRender={actionsFunc}
        />
      </DataGrid>
      {open && (<ReferPatientModal {...{ open, setOpen, selectedRowData }} />)}
      {consultOpen && (<ConsultPatientModal
        {...{ consultOpen, setConsultOpen, selectedRowData }}
      />)}
      {prescribeOpen && (<PrescribePatientModal
        {...{ prescribeOpen, setPrescribeOpen, selectedRowData }}
      />)}
      {labOpen && (<LabModal
        {...{ labOpen, setLabOpen, selectedRowData }}
      />)}
      {/* {resultOpen && (<ViewAddedResults resultOpen={resultOpen} setResultOpen={setResultOpen} selectedData={selectedRowData}
      />)} */}
      {resultOpen && (<ApproveResults selectedData={selectedRowData} approveOpen={resultOpen} setApproveOpen={setResultOpen} />)}

      {admitOpen && (<AdmitModal admitOpen={admitOpen} setAdmitOpen={setAdmitOpen} selectedRowdata={selectedRowData} onAdmitted={loadProcesses} />)}

      {recordsKind && (<PatientRecordsModal
        open={!!recordsKind}
        setOpen={(value) => { if (!value) setRecordsKind(null); }}
        patientId={selectedRowData.patient}
        kind={recordsKind}
      />)}

      {aiTriageOpen && (<AITriageModal
        open={aiTriageOpen}
        setOpen={setAiTriageOpen}
        selectedRowData={selectedRowData}
      />)}
    </section>
  );
};

export default DoctorPatientDataGrid;
