import axios from "axios";
import { APP_API_URL } from "@/assets/api-endpoints";
import UseAxios from "@/assets/hooks/use-axios";
import { apiErrorMessage } from "@/assets/api-error";


export const fetchServices = () => {
    return new Promise((resolve, reject) => {
        axios.get(`${APP_API_URL.FETCH_SERVICES}`)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const fetchPatient = (auth, processsFilter = { search: "" }, selectedSearchFilter = { label: "", value: "" }) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.get(`${APP_API_URL.FETCH_PATIENT}`, {
            params: {
                search_field: selectedSearchFilter.value ? selectedSearchFilter.value : null,
                search_value: processsFilter.search,
                // 'today': only patients with a visit today.
                visited_on: processsFilter.visited_on || null,
            }
        })
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const fetchPatientById = (patient_id, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.get(`${APP_API_URL.FETCH_PATIENT_BY_ID}`, {
            params: {
                patient_id: patient_id
            }
        })
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}


export const searchPatients = (first_name) => {
    return new Promise((resolve, reject) => {
        console.log("PATIENT_URL ", `${APP_API_URL.SEARCH_PATIENT}`)
        axios.get(`${APP_API_URL.SEARCH_PATIENT}`, {
            params: {
                first_name: first_name,
            }
        })
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const fetchPatientProfile = (auth, userId) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.get(`${APP_API_URL.GET_PATIENT_PROFILE}`, {
            params: {
                userId: userId
            }
        })
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const createPatient = (payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.post(`${APP_API_URL.CREATE_PATIENT}`, payload)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const editPatient = (payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.patch(`${APP_API_URL.EDIT_PATIENT}`, payload)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                console.log("EDIT_ERROR ", err)
                reject(apiErrorMessage(err, "Failed to update patient"))
            })
    })
}

export const deletePatient = (id, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.post(`${APP_API_URL.DELETE_PATIENT}`, { id })
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                console.log("DELETE_ERROR ", err)
                reject(err.response?.data?.error_message)
            })
    })
}


export const prescribePatient = (payload) => {
    return new Promise((resolve, reject) => {
        axios.post(`${APP_API_URL.PRESCRIBE}`, payload)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const assignDoctor = (payload) => {
    return new Promise((resolve, reject) => {
        axios.post(`${APP_API_URL.ASSIGN_DOCTOR}`, payload)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

// A patient's past records of one kind ('notes', 'referrals' or
// 'prescriptions'), newest first, from every visit, outpatient or inpatient.
export const fetchPatientRecords = (auth, patient_id, kind) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.get(`${APP_API_URL.PATIENT_RECORDS}`, {
            params: { patient_id, kind }
        })
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

// Consult are clinical notes made by doctors during patient consultation
export const consultPatient = (auth, payload) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.post(`${APP_API_URL.CONSULT_PATIENT}`, payload)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

// Consult are clinical notes made by doctors during patient consultation
export const updatePatientConsult = (auth, payload, consult_id) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.patch(`${APP_API_URL.CONSULT_PATIENT}`, payload, {
            params: {
                consult_id: consult_id
            }
        })
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const referPatient = (auth, payload) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.post(`${APP_API_URL.REFER_PATIENT}`, payload)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const updatePatientRefer = (auth, payload, refer_id) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.patch(`${APP_API_URL.REFER_PATIENT}`, payload, {
            params: {
                refer_id: refer_id
            }
        })
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const prescribeDrug = (payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.post(`${APP_API_URL.PRESCRIBE_DRUG}`, payload)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const updatePrescribeDrug = (payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.patch(`${APP_API_URL.PRESCRIBE_DRUG}`, payload)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const createPrescription = (payload, auth) => {
    // Must go through UseAxios: the proxy forwards the Authorization header to
    // the backend, so a bare axios call here is an unauthenticated request.
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.post(`${APP_API_URL.CREATE_PRESCRIPTION}`, payload)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const updatePrescription = (prescription_id, payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.patch(`${APP_API_URL.CREATE_PRESCRIPTION}`, payload, {
            params: {
                prescription_id: prescription_id
            }
        })
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const fetchPatientTriage = (id, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.get(`${APP_API_URL.GET_PATIENT_TRIAGE}`, {
            params: {
                id: id
            }
        })
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const updatePatientTriage = (id, payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.put(`${APP_API_URL.GET_PATIENT_TRIAGE}`, payload, {
            params: {
                id: id
            }
        })
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const fetchPatientPrescribeDrugs = (patient_id) => {
    return new Promise((resolve, reject) => {
        axios.get(`${APP_API_URL.PRESCRIBE_DRUG_BY_PATIENT_ID}`, {
            params: {
                patient_id: patient_id
            }
        })
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

// How many of the most recent visits a work queue loads. Older ones are found
// by searching, which the backend does across all of them.
export const DEFAULT_PROCESSES_PAGE_SIZE = 200;

export const fetchAllAttendanceProcesses = (auth, process_id = null, processsFilter, selectedSearchFilter) => {
    const axiosInstance = UseAxios(auth);
    // A list is paged by the backend ({count, results}); a single visit
    // (process_id) comes back as the object itself.
    const params = {
        process_id: process_id,
        search_field: selectedSearchFilter?.value ? selectedSearchFilter.value : null,
        search_value: processsFilter?.search || null,
        track: processsFilter?.track || null,
        // 'today': only visits made today.
        visited_on: processsFilter?.visited_on || null,
        // true: only visits with a sample still to collect (phlebotomy).
        samples_pending: processsFilter?.samples_pending ? true : null,
        page_size: process_id ? null : (processsFilter?.page_size || DEFAULT_PROCESSES_PAGE_SIZE),
    };

    return new Promise((resolve, reject) => {
        axiosInstance.get(`${APP_API_URL.PATIENT_ATTENDANCE_PROCESS}`, { params })
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const initiateNewAttendanceProcesses = (payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.post(`${APP_API_URL.PATIENT_ATTENDANCE_PROCESS}`, payload)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const updateAttendanceProcesses = (payload, process_id, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.patch(`${APP_API_URL.PATIENT_ATTENDANCE_PROCESS}`, payload, {
            params: {
                process_id: process_id
            }
        })
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const patientNextOfKin = (payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.post(`${APP_API_URL.PATIENT_KIN}`, payload)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const patientNextOfKinContact = (payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.post(`${APP_API_URL.PATIENT_KIN_CONTACT}`, payload)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const fetchTriageSettings = (auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.get(`${APP_API_URL.TRIAGE_SETTINGS}`)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const updateTriageSettings = (payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.patch(`${APP_API_URL.TRIAGE_SETTINGS}`, payload)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}