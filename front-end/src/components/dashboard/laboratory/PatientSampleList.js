import React, { useEffect, useState } from 'react'
import dynamic from "next/dynamic";
import { Column, Pager, Paging, Scrolling } from "devextreme-react/data-grid";
import { useDispatch, useSelector } from 'react-redux';
import { LuMoreHorizontal } from 'react-icons/lu';
import { BiPaperPlane } from 'react-icons/bi';

import { useAuth } from '@/assets/hooks/use-auth';
import CmtDropdownMenu from '@/assets/DropdownMenu';
import { getAllPhlebotomySamples, getAllReleasedSamples } from '@/redux/features/laboratory';
import { getAllPatients } from '@/redux/features/patients';
import ReleaseSampleModal from './modals/ReleaseSampleModal';

const DataGrid = dynamic(() => import("devextreme-react/data-grid"), {
    ssr: false,
});

const allowedPageSizes = [5, 10, 'all'];

const getActions = () => [
    {
        action: 'release',
        label: 'Release Sample',
        icon: <BiPaperPlane className="text-primary text-xl mx-2" />,
    },
];

const PatientSampleList = () => {
    const auth = useAuth();
    const dispatch = useDispatch();
    const [showPageSizeSelector] = useState(true);
    const [showInfo] = useState(true);
    const [showNavButtons] = useState(true);
    const [releaseOpen, setReleaseOpen] = useState(false);
    const [selectedSample, setSelectedSample] = useState(null);
    const [searchQuery, setSearchQuery] = useState('');

    const { phlebotomySamples, releasedSamples } = useSelector((store) => store.laboratory);
    const { processes, patients } = useSelector((store) => store.patient);

    const userActions = getActions();

    // Set of released patient_sample IDs for fast lookup
    const releasedIds = new Set(releasedSamples.map(rs => rs.patient_sample));

    // Only collected & not released
    const collectedSamples = phlebotomySamples
        .filter(ps => ps.is_sample_collected && !releasedIds.has(ps.id))
        .map(ps => {
            // The sample carries its visit's track number and patient; the
            // store's visits are only the fallback (they hold one recent page,
            // not every visit).
            const process = ps.track_number ? null : processes.find(p => p.process_test_req === ps.process);
            const patient = process ? patients.find(pt => pt.id === process.patient) : null;
            return {
                ...ps,
                track_number: ps.track_number || (process ? process.track_number : ''),
                patient_name: ps.patient_name || process?.patient_name
                    || (patient ? `${patient.first_name} ${patient.second_name}` : ''),
                patient_id: ps.patient_number || (process ? process.patient_number : ''),
            };
        });

    // One box searches every column shown: sample code, patient ID and name,
    // track number and specimen.
    const query = searchQuery.trim().toLowerCase();
    const filteredSamples = query
        ? collectedSamples.filter(ps => [
            ps.patient_sample_code, ps.patient_id, ps.patient_name, ps.track_number, ps.specimen_name,
        ].some(value => String(value ?? '').toLowerCase().includes(query)))
        : collectedSamples;

    useEffect(() => {
        dispatch(getAllPhlebotomySamples(auth));
        dispatch(getAllReleasedSamples(auth));
        dispatch(getAllPatients(auth));
    }, []);

    const onMenuClick = (menu, data) => {
        if (menu.action === 'release') {
            setSelectedSample(data);
            setReleaseOpen(true);
        }
    };

    const actionsFunc = ({ data }) => (
        <CmtDropdownMenu
            sx={{ cursor: 'pointer' }}
            items={userActions}
            onItemClick={(menu) => onMenuClick(menu, data)}
            TriggerComponent={<LuMoreHorizontal className="cursor-pointer text-xl" />}
        />
    );

    return (
        <div className='p-4'>
            <h2 className='my-6 font-bold text-xl'>Patient Samples</h2>
            <div className="flex items-center rounded-lg bg-white px-2 mb-4 w-full md:w-1/3">
                <img className="h-4 w-4" src='/images/svgs/search.svg' alt="" />
                <input
                    className="py-2 w-full px-4 bg-transparent rounded-lg focus:outline-none placeholder-font font-thin text-sm"
                    onChange={(e) => setSearchQuery(e.target.value)}
                    value={searchQuery}
                    placeholder="Search by sample code, patient ID, name, track no. or specimen"
                />
            </div>
            <DataGrid
                dataSource={filteredSamples}
                allowColumnReordering={true}
                rowAlternationEnabled={true}
                showBorders={true}
                remoteOperations={true}
                showColumnLines={true}
                showRowLines={true}
                wordWrapEnabled={true}
                allowPaging={true}
                className="shadow-xl"
            >
                <Scrolling rowRenderingMode='virtual'></Scrolling>
                <Paging defaultPageSize={10} />
                <Pager
                    visible={true}
                    allowedPageSizes={allowedPageSizes}
                    showPageSizeSelector={showPageSizeSelector}
                    showInfo={showInfo}
                    showNavigationButtons={showNavButtons}
                />
                <Column dataField="patient_sample_code" caption="Sample Code" />
                <Column dataField="patient_id" caption="Patient ID" />
                <Column dataField="patient_name" caption="Patient Name" />
                <Column dataField="track_number" caption="Process Track No." />
                <Column dataField="specimen_name" caption="Specimen" />
                <Column dataField="collected_on" caption="Collected On" />
                <Column dataField="is_retested" caption="Retested" dataType="boolean" />
                <Column
                    caption=""
                    width={50}
                    cellRender={actionsFunc}
                />
            </DataGrid>

            <ReleaseSampleModal
                open={releaseOpen}
                setOpen={setReleaseOpen}
                selectedSample={selectedSample}
            />
        </div>
    );
};

export default PatientSampleList;
