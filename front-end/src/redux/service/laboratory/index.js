import axios from "axios";
import { APP_API_URL } from "@/assets/api-endpoints";
import UseAxios from "@/assets/hooks/use-axios";
import { apiErrorMessage } from "@/assets/api-error";


export const fetchLabResults = (auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.get(`${APP_API_URL.FETCH_LAB_RESULTS}`, auth)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const fetchLabRequests = (auth, process_id = "") => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.get(`${APP_API_URL.FETCH_LAB_REQUESTS}`, {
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

export const fetchLabRequestsDetails = (test_id, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.get(`${APP_API_URL.FETCH_ONE_LAB_REQUESTS}`, {
            params: {
                test_id: test_id
            }
        }, auth)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}


export const fetchQualitativeLabRequests = (auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.get(`${APP_API_URL.QUALITATIVE_LAB_TEST_RESULTS}`, auth)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const fetchLabEquipment = (auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.get(`${APP_API_URL.FETCH_LAB_EQUIPMENT}`, auth)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const createLabEquipment = (auth, payload) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.post(`${APP_API_URL.FETCH_LAB_EQUIPMENT}`, payload)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const updateLabEquipment = (equipment_id, payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.patch(`${APP_API_URL.FETCH_LAB_EQUIPMENT}`, payload, {
            params: {
                equipment_id: equipment_id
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

export const fetchLabTestPanels = (auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.get(`${APP_API_URL.FETCH_LAB_TEST_PANELS}`, auth)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const createLabTestPanels = (payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.post(`${APP_API_URL.FETCH_LAB_TEST_PANELS}`, payload)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const updateLabTestPanel = (panel_id, payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.patch(`${APP_API_URL.FETCH_LAB_TEST_PANELS}`, payload, {
            params: {
                panel_id: panel_id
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

export const sendLabRequestsPanels = (payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.post(`${APP_API_URL.FETCH_LAB_TEST_REQUEST_PANELS}`, payload)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const updateLabRequestPanels = (payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.patch(`${APP_API_URL.FETCH_LAB_TEST_REQUEST_PANELS}`, payload)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

// Change an entered result; a reason is required and the result goes back
// for approval.
export const editLabRequestPanelResult = (panelId, payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.post(`${APP_API_URL.EDIT_LAB_RESULT}`, { id: panelId, ...payload })
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const updateLabRequestPanelResult = (panelId, payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.put(`${APP_API_URL.FETCH_LAB_TEST_REQUEST_PANELS}${panelId}/`, payload)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}


export const fetchLabTestPanelsByProfileId = (profile_id, auth) => {

    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.get(`${APP_API_URL.FETCH_LAB_TEST_PANELS_BY_PROFILE_ID}`, {
            params: {
                profile_id: profile_id,
            },
        })
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const sendLabRequests = (payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.post(`${APP_API_URL.SEND_LAB_REQUESTS}`, payload, auth)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const updateLabRequest = (test_req_id, payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.patch(`${APP_API_URL.SEND_LAB_REQUESTS}`, payload, {
            params: {
                test_id: test_req_id
            }
        }
        )
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const sendLabResults = (payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.post(`${APP_API_URL.SEND_LAB_RESULTS}`, payload, auth)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const sendLabResultQualitative = (payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.post(`${APP_API_URL.QUALITATIVE_LAB_TEST_RESULTS}`, payload, auth)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const addTestResultPanel = (payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.post(`${APP_API_URL.FETCH_LAB_TEST_RESULT_PANELS}`, payload, auth)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const addQualitativeTestResultPanel = (payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.post(`${APP_API_URL.QUALITATIVE_LAB_TEST_RESULTS_PANEL_ITEM}`, payload, auth)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const sendToEquipment = (payload) => {
    return new Promise((resolve, reject) => {
        fetch(APP_API_URL.LAB_EQUIPMENT_PARSER, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(payload)
        })
            .then(response => response.json())
            .then(result => {
                if (result.status === 'error') {
                    reject({
                        status: 'error',
                        message: result.message || 'Equipment communication error'
                    });
                } else {
                    resolve({
                        status: 'success',
                        message: result.message || 'Successfully sent to equipment'
                    });
                }
            })
            .catch(err => {
                console.error('Equipment communication error:', err);
                reject({
                    status: 'error',
                    message: err.message || 'Failed to communicate with equipment'
                });
            });
    });
};

export const publicLabRequest = (payload) => {

    console.log("THIS IS THE PAYLOAD", payload)
    return new Promise((resolve, reject) => {
        axios.post(`${APP_API_URL.PUBLIC_LAB_REQUEST}`, payload)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const fetchPublicLabRequests = (auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.get(`${APP_API_URL.PUBLIC_LAB_REQUEST}`, auth)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const updatePublicLabRequest = (payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.put(`${APP_API_URL.PUBLIC_LAB_REQUEST}`, payload)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const fetchLabTestProfile = (auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.get(`${APP_API_URL.FETCH_LAB_TEST_PROFILE}`)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const createLabTestProfile = (payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.post(`${APP_API_URL.FETCH_LAB_TEST_PROFILE}`, payload)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })

}

export const updateLabTestProfile = (profile_id, payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.patch(`${APP_API_URL.FETCH_LAB_TEST_PROFILE}`, payload, {
            params: {
                profile_id: profile_id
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

export const fetchSpecificPatientLabRequests = (patient_id, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.get(`${APP_API_URL.FETCH_LAB_REQUESTS_BY_PATIENT_ID}`, {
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


export const fetchLabTestPanelsByTestRequestId = (test_request_id, auth) => {

    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.get(`${APP_API_URL.GET_LAB_TEST_PANELS_BY_LAB_TEST_REQUEST_ID}`, {
            params: {
                test_request_id: test_request_id,
            },
        })
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const fetchLabTestPanelsBySpecificSample = (sample_id, auth) => {

    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.get(`${APP_API_URL.PANELS_BY_SAMPLE_ID}`, {
            params: {
                sample_id: sample_id,
            },
        })
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const fetchLabTestByProcessId = (process_id, auth) => {

    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.get(`${APP_API_URL.LAB_TEST_REQ_BY_PROCESS_ID}`, {
            params: {
                process_id: process_id,
            },
        })
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}


export const fetchResultPanelsByResultsId = (result_id, auth) => {

    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.get(`${APP_API_URL.FETCH_PANELS_BY_RESULT}`, {
            params: {
                result_id: result_id,
            },
        })
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const fetchQualitativeResultPanelsByResultsId = (result_id, auth) => {

    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.get(`${APP_API_URL.FETCH_QUALITATIVE_PANELS_BY_RESULT}`, {
            params: {
                result_id: result_id,
            },
        })
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const approveLabResult = (payload, auth) => {
    const axiosInstance = UseAxios(auth);

    return new Promise((resolve, reject) => {
        axiosInstance.post(`${APP_API_URL.APPROVE_LAB_RESULTS}`, payload)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })

}

export const approveQualitativeLabResult = (payload, auth) => {
    const axiosInstance = UseAxios(auth);

    return new Promise((resolve, reject) => {
        axiosInstance.post(`${APP_API_URL.APPROVE_QUALITATIVE_LAB_RESULTS}`, payload)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const fetchSamplesForSpecificProcess = (process_id, auth) => {

    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.get(`${APP_API_URL.SAMPLES_BY_process_ID}`, {
            params: {
                process_id: process_id,
            },
        })
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })

}

export const fetchSpecimens = (auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.get(`${APP_API_URL.SPECIMENS}`)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })

}

export const createSpecimen = (payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.post(`${APP_API_URL.SPECIMENS}`, payload)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })

}


export const updateSpecimen = (specimen_id, payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.patch(`${APP_API_URL.SPECIMENS}`, payload, {
            params: {
                specimen_id: specimen_id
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

export const fetchReferenceValues = (auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.get(`${APP_API_URL.REFERENCE_VALUES}`)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const createReferenceValue = (payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.post(`${APP_API_URL.REFERENCE_VALUES}`, payload)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const updateReferenceValue = (reference_value_id, payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.patch(`${APP_API_URL.REFERENCE_VALUES}`, payload, {
            params: {
                reference_value_id: reference_value_id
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

// params: { results_pending: true } for only the collected samples that still
// have a test without a result (result entry).
export const fetchPhlebotomySamples = (auth, params = {}) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.get(`${APP_API_URL.PHLEBOTOMY_PATIENT_SAMPLES}`, { params })
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const updatePhlebotomySamples = (payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.patch(`${APP_API_URL.PHLEBOTOMY_PATIENT_SAMPLES}`, payload)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

// Reagent Stock Management
export const fetchLowStockReagents = (auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.get(`${APP_API_URL.BASE_URL}/lab/reagent-stock/low-stock/`)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const fetchRecentReagentUsage = (auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.get(APP_API_URL.RECENT_REAGENT_USAGE)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const fetchReagentConsumptionReport = (startDate, endDate, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.get(`${APP_API_URL.BASE_URL}/lab/reagent-consumption/report/`, {
            params: {
                start_date: startDate,
                end_date: endDate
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

export const fetchLabTestInterpretations = (auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.get(`${APP_API_URL.LAB_TEST_INTERPRETATIONS}`)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const createLabTestInterpretation = (payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.post(`${APP_API_URL.LAB_TEST_INTERPRETATIONS}`, payload)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const updateLabTestInterpretation = (id, payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.patch(`${APP_API_URL.LAB_TEST_INTERPRETATIONS}`, payload, {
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

export const deleteLabTestInterpretation = (id, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.delete(`${APP_API_URL.LAB_TEST_INTERPRETATIONS}`, {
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

export const fetchLabSettings = (auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.get(`${APP_API_URL.LAB_SETTINGS}/get_settings/`)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const updateLabSettings = (payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.put(`${APP_API_URL.LAB_SETTINGS}/`, payload)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

// Archive CRUD
export const fetchArchives = (auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.get(`${APP_API_URL.ARCHIVE}`)
            .then((res) => resolve(res.data))
            .catch((err) => reject(apiErrorMessage(err)))
    })
}

export const createArchive = (payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.post(`${APP_API_URL.ARCHIVE}`, payload)
            .then((res) => resolve(res.data))
            .catch((err) => reject(apiErrorMessage(err)))
    })
}

export const updateArchive = (id, payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.patch(`${APP_API_URL.ARCHIVE}?id=${id}`, payload)
            .then((res) => resolve(res.data))
            .catch((err) => reject(apiErrorMessage(err)))
    })
}

export const deleteArchive = (id, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.delete(`${APP_API_URL.ARCHIVE}?id=${id}`)
            .then((res) => resolve(res.data))
            .catch((err) => reject(apiErrorMessage(err)))
    })
}

// Component CRUD
export const fetchArchiveComponents = (auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.get(`${APP_API_URL.ARCHIVE_COMPONENT}`)
            .then((res) => resolve(res.data))
            .catch((err) => reject(apiErrorMessage(err)))
    })
}

export const createArchiveComponent = (payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.post(`${APP_API_URL.ARCHIVE_COMPONENT}`, payload)
            .then((res) => resolve(res.data))
            .catch((err) => reject(apiErrorMessage(err)))
    })
}

export const updateArchiveComponent = (id, payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.patch(`${APP_API_URL.ARCHIVE_COMPONENT}?id=${id}`, payload)
            .then((res) => resolve(res.data))
            .catch((err) => reject(apiErrorMessage(err)))
    })
}

export const deleteArchiveComponent = (id, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.delete(`${APP_API_URL.ARCHIVE_COMPONENT}?id=${id}`)
            .then((res) => resolve(res.data))
            .catch((err) => reject(apiErrorMessage(err)))
    })
}

// Section CRUD
export const fetchArchiveSections = (auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.get(`${APP_API_URL.ARCHIVE_SECTION}`)
            .then((res) => resolve(res.data))
            .catch((err) => reject(apiErrorMessage(err)))
    })
}

export const createArchiveSection = (payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.post(`${APP_API_URL.ARCHIVE_SECTION}`, payload)
            .then((res) => resolve(res.data))
            .catch((err) => reject(apiErrorMessage(err)))
    })
}

export const updateArchiveSection = (id, payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.patch(`${APP_API_URL.ARCHIVE_SECTION}?id=${id}`, payload)
            .then((res) => resolve(res.data))
            .catch((err) => reject(apiErrorMessage(err)))
    })
}

export const deleteArchiveSection = (id, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.delete(`${APP_API_URL.ARCHIVE_SECTION}?id=${id}`)
            .then((res) => resolve(res.data))
            .catch((err) => reject(apiErrorMessage(err)))
    })
}

// Rack CRUD
export const fetchArchiveRacks = (auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.get(`${APP_API_URL.ARCHIVE_RACK}`)
            .then((res) => resolve(res.data))
            .catch((err) => reject(apiErrorMessage(err)))
    })
}

export const createArchiveRack = (payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.post(`${APP_API_URL.ARCHIVE_RACK}`, payload)
            .then((res) => resolve(res.data))
            .catch((err) => reject(apiErrorMessage(err)))
    })
}

export const updateArchiveRack = (id, payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.patch(`${APP_API_URL.ARCHIVE_RACK}?id=${id}`, payload)
            .then((res) => resolve(res.data))
            .catch((err) => reject(apiErrorMessage(err)))
    })
}

export const deleteArchiveRack = (id, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.delete(`${APP_API_URL.ARCHIVE_RACK}?id=${id}`)
            .then((res) => resolve(res.data))
            .catch((err) => reject(apiErrorMessage(err)))
    })
}

// Position CRUD
export const fetchArchivePositions = (auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.get(`${APP_API_URL.ARCHIVE_POSITION}`)
            .then((res) => resolve(res.data))
            .catch((err) => reject(apiErrorMessage(err)))
    })
}

export const createArchivePosition = (payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.post(`${APP_API_URL.ARCHIVE_POSITION}`, payload)
            .then((res) => resolve(res.data))
            .catch((err) => reject(apiErrorMessage(err)))
    })
}

export const updateArchivePosition = (id, payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.patch(`${APP_API_URL.ARCHIVE_POSITION}?id=${id}`, payload)
            .then((res) => resolve(res.data))
            .catch((err) => reject(apiErrorMessage(err)))
    })
}

export const deleteArchivePosition = (id, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.delete(`${APP_API_URL.ARCHIVE_POSITION}?id=${id}`)
            .then((res) => resolve(res.data))
            .catch((err) => reject(apiErrorMessage(err)))
    })
}

// PatientSampleArchive CRUD
export const fetchPatientSampleArchives = (auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.get(`${APP_API_URL.PATIENT_SAMPLE_ARCHIVE}`)
            .then((res) => resolve(res.data))
            .catch((err) => reject(apiErrorMessage(err)))
    })
}

export const createPatientSampleArchive = (payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.post(`${APP_API_URL.PATIENT_SAMPLE_ARCHIVE}`, payload)
            .then((res) => resolve(res.data))
            .catch((err) => reject(apiErrorMessage(err)))
    })
}

export const updatePatientSampleArchive = (id, payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.patch(`${APP_API_URL.PATIENT_SAMPLE_ARCHIVE}?id=${id}`, payload)
            .then((res) => resolve(res.data))
            .catch((err) => reject(apiErrorMessage(err)))
    })
}

export const deletePatientSampleArchive = (id, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.delete(`${APP_API_URL.PATIENT_SAMPLE_ARCHIVE}?id=${id}`)
            .then((res) => resolve(res.data))
            .catch((err) => reject(apiErrorMessage(err)))
    })
}

// Released Samples
export const fetchReleasedSamples = (auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.get(`${APP_API_URL.RELEASED_SAMPLES}`)
            .then((res) => resolve(res.data))
            .catch((err) => reject(apiErrorMessage(err)))
    })
}

export const createReleasedSample = (payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.post(`${APP_API_URL.RELEASED_SAMPLES}`, payload)
            .then((res) => resolve(res.data))
            .catch((err) => reject(err))
    })
}

export const fetchTestPanelReagents = (testPanelId, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.get(`${APP_API_URL.TEST_PANEL_REAGENTS}`, {
            params: { test_panel: testPanelId }
        })
            .then((res) => resolve(res.data))
            .catch((err) => reject(err))
    })
}

export const createTestPanelReagent = (payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.post(`${APP_API_URL.TEST_PANEL_REAGENTS}`, payload)
            .then((res) => resolve(res.data))
            .catch((err) => reject(err))
    })
}

export const updateTestPanelReagent = (id, payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.patch(`${APP_API_URL.TEST_PANEL_REAGENTS}/${id}`, payload)
            .then((res) => resolve(res.data))
            .catch((err) => reject(err))
    })
}

export const deleteTestPanelReagent = (id, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.delete(`${APP_API_URL.TEST_PANEL_REAGENTS}/${id}`)
            .then((res) => resolve(res.data))
            .catch((err) => reject(err))
    })
}


// Rejects with the backend's validation body (field -> messages) rather than
// axios' generic message, so the walk-in form can say what was wrong.
export const createWalkInLabRequest = (payload, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance.post(`${APP_API_URL.WALK_IN_LAB_REQUESTS}`, payload)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(err.response?.data ?? err.message)
            })
    })
}

// `search` is a string, or {id} for one known patient.
export const searchWalkInPatients = (search, auth) => {
    const axiosInstance = UseAxios(auth);
    const params = typeof search === 'object' ? search : { search };
    return new Promise((resolve, reject) => {
        axiosInstance.get(`${APP_API_URL.WALK_IN_PATIENT_SEARCH}`, { params })
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}
