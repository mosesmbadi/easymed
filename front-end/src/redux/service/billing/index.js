import axios from "axios";
import { APP_API_URL } from "@/assets/api-endpoints";
import UseAxios from "@/assets/hooks/use-axios";
import { apiErrorMessage } from "@/assets/api-error";


export const fetchPatientBillingAppointments = (patient__id) =>{
    return new Promise((resolve,reject) =>{
        axios.get(`${APP_API_URL.FETCH_PATIENT_BILLING_APPOINTMENTS}`,{
            params:{
                patient__id: patient__id,
            }
        })
            .then((res) =>{
                resolve(res.data)
            })
            .catch((err) =>{
                reject(apiErrorMessage(err))
            })
    })
}

export const fetchPatientBillingLabRequest = (patient_id) =>{
    // const axiosInstance = UseAxios(auth);
    return new Promise((resolve,reject) =>{
        axios.get(`${APP_API_URL.FETCH_PATIENT_BILLING_LAB_REQUEST}`,{
            params:{
                patient_id: patient_id,
            }
        })
            .then((res) =>{
                resolve(res.data)
            })
            .catch((err) =>{
                reject(apiErrorMessage(err))
            })
    })
}

export const fetchPatientBillingPrescribedDrug = (patient_id) =>{
    // const axiosInstance = UseAxios(auth);
    return new Promise((resolve,reject) =>{
        axios.get(`${APP_API_URL.FETCH_PATIENT_BILLING_PRESCRIBED_DRUG}`,{
            params:{
                patient_id: patient_id,
            }
        })
            .then((res) =>{
                resolve(res.data)
            })
            .catch((err) =>{
                reject(apiErrorMessage(err))
            })
    })
}

export const billingInvoiceItems = (auth,payloads) =>{
    const axiosInstance = UseAxios(auth);
    const requestData = {
        auth,
        ...payloads,
      };
    return new Promise((resolve,reject) =>{
        axiosInstance.post(`${APP_API_URL.BILLING_INVOICE_ITEMS}`,requestData)
            .then((res) =>{
                resolve(res.data)
            })
            .catch((err) =>{
                reject(apiErrorMessage(err))
            })
    })
}

export const updateInvoiceItems = (auth,payloads, invoice_item) =>{
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve,reject) =>{
        axiosInstance.patch(`${APP_API_URL.BILLING_INVOICE_ITEMS}`,payloads , {
            params: {
                invoice_item:invoice_item
            }
        })
            .then((res) =>{
                resolve(res.data)
            })
            .catch((err) =>{
                console.log("THZ THE FUCKING ERROR", err)
                if(err.response.status === 422){
                    reject(err.response.data.error)
                }else{
                    reject(apiErrorMessage(err))
                }
            })
    })
}

export const getBillingInvoiceItems = (auth) =>{
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve,reject) =>{
        axiosInstance.get(`${APP_API_URL.BILLING_INVOICE_ITEMS}`)
            .then((res) =>{
                resolve(res.data)
            })
            .catch((err) =>{
                reject(apiErrorMessage(err))
            })
    })
}

export const billingInvoices = (auth,payload) =>{
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve,reject) =>{
        axiosInstance.post(`${APP_API_URL.BILLING_INVOICES}`,payload,auth)
            .then((res) =>{
                resolve(res.data)
            })
            .catch((err) =>{
                reject(apiErrorMessage(err))
            })
    })
}

export const allocatePayment = (auth, payload) =>{
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve,reject) =>{
        axiosInstance.post(`/api/billing/allocate-payment`, payload)
            .then((res) =>{
                resolve(res.data)
            })
            .catch((err) =>{
                reject(apiErrorMessage(err))
            })
    })
}

export const updateInvoices = (auth, invoice, payload) =>{
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve,reject) =>{
        axiosInstance.patch(`${APP_API_URL.BILLING_INVOICES}`,payload,{
            params: {
                invoice_id: invoice
            }
        })
            .then((res) =>{
                resolve(res.data)
            })
            .catch((err) =>{
                reject(apiErrorMessage(err))
            })
    })
}

export const payBillingInvoices = (auth,payload) =>{
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve,reject) =>{
        axiosInstance.put(`${APP_API_URL.BILLING_INVOICES}`,payload,auth)
            .then((res) =>{
                resolve(res.data)
            })
            .catch((err) =>{
                reject(apiErrorMessage(err))
            })
    })
}


export const fetchInvoices = (auth, processFilter, selectedSearchFilter, status) =>{
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve,reject) =>{
        axiosInstance.get(`${APP_API_URL.FETCH_INVOICES}`, {
            params: {
                search_field: selectedSearchFilter.value ? selectedSearchFilter.value : null,
                search_value: processFilter.search,
                status: status && status !== 'all' ? status : undefined,
            }
        })
            .then((res) =>{
                resolve(res.data)
            })
            .catch((err) =>{
                reject(apiErrorMessage(err))
            })
    })
}

export const fetchPatientInvoices = (auth, patient_id, status) =>{
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve,reject) =>{
        axiosInstance.get(`${APP_API_URL.FeTCH_PATIENT_INVOICES}`,{
            params:{
                patient_id: patient_id,
                status: status,
            }
        })
            .then((res) =>{
                resolve(res.data)
            })
            .catch((err) =>{
                reject(apiErrorMessage(err))
            })
    })
}

export const fetchInsuranceInvoices = (auth, insurance_id, status) =>{
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve,reject) =>{
        axiosInstance.get(`${APP_API_URL.FETCH_INSURANCE_INVOICES}`,{
            params:{
                insurance_id: insurance_id,
                status: status,
            }
        })
            .then((res) =>{
                resolve(res.data)
            })
            .catch((err) =>{
                reject(apiErrorMessage(err))
            })
    })
}

export const fetchInvoiceItemsByInvoiceId = (auth, invoice_id) =>{
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve,reject) =>{
        axiosInstance.get(`${APP_API_URL.FETCH_INVOICE_ITEMS_BY_INVOICE}`,{
            params:{
                invoice_id: invoice_id,
            }
        })
            .then((res) =>{
                resolve(res.data)
            })
            .catch((err) =>{
                reject(apiErrorMessage(err))
            })
    })
}


const errorDetail = (err) => {
    const data = err.response?.data;
    if (typeof data?.detail === "string") return data.detail;
    if (data && typeof data === "object") return Object.values(data).flat().join(" ");
    return err.message;
};

export const applyInvoiceDiscount = (auth, id, amount) =>
    UseAxios(auth)
        .post(APP_API_URL.INVOICE_DISCOUNT, { id, amount })
        .then((res) => res.data)
        .catch((err) => { throw errorDetail(err); });

export const fetchCreditNotes = (auth) =>
    UseAxios(auth).get(APP_API_URL.CREDIT_NOTES).then((res) => res.data);

export const issueCreditNote = (auth, payload) =>
    UseAxios(auth)
        .post(APP_API_URL.CREDIT_NOTES, payload)
        .then((res) => res.data)
        .catch((err) => { throw errorDetail(err); });

export const searchInvoices = (auth, search) =>
    UseAxios(auth)
        .get(APP_API_URL.SEARCH_INVOICES, { params: { search } })
        .then((res) => res.data);

export const openCreditNotePdf = async (auth, id) => {
    const res = await UseAxios(auth).get(APP_API_URL.CREDIT_NOTE_PDF, {
        params: { id },
        responseType: "blob",
    });
    window.open(URL.createObjectURL(res.data), "_blank");
};

export const fetchAccountTransfers = (auth, params = {}) =>
    UseAxios(auth)
        .get(APP_API_URL.ACCOUNT_TRANSFERS, { params })
        .then((res) => res.data);

export const makeAccountTransfer = (auth, payload) =>
    UseAxios(auth)
        .post(APP_API_URL.ACCOUNT_TRANSFERS, payload)
        .then((res) => res.data)
        .catch((err) => { throw errorDetail(err); });

export const reverseAccountTransfer = (auth, id) =>
    UseAxios(auth)
        .post(APP_API_URL.ACCOUNT_TRANSFER_REVERSE, { id })
        .then((res) => res.data)
        .catch((err) => { throw errorDetail(err); });

export const fetchPaymentModes = (auth) =>{
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve,reject) =>{
        axiosInstance.get(`${APP_API_URL.PAYMENT_MODES}`)
            .then((res) =>{
                resolve(res.data)
            })
            .catch((err) =>{
                reject(apiErrorMessage(err))
            })
    })
}

export const fetchPaymentReceipts = (auth, params = {}) =>{
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve,reject) =>{
        axiosInstance.get(`/api/billing/payment-receipts/`, { params })
            .then((res) =>{
                resolve(res.data)
            })
            .catch((err) =>{
                reject(apiErrorMessage(err))
            })
    })
}

// Put a receipt's unallocated credit on some of the payer's invoices.
export const applyReceiptCredit = (auth, receiptId, invoiceIds) =>{
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve,reject) =>{
        axiosInstance.post(`/api/billing/payment-receipt-apply`, { id: receiptId, invoice_ids: invoiceIds })
            .then((res) =>{
                resolve(res.data)
            })
            .catch((err) =>{
                reject(apiErrorMessage(err))
            })
    })
}

export const createPaymentModes = (auth, payload) =>{
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve,reject) =>{
        axiosInstance.post(`${APP_API_URL.PAYMENT_MODES}`,payload)
            .then((res) =>{
                resolve(res.data)
            })
            .catch((err) =>{
                reject(apiErrorMessage(err))
            })
    })
}

export const updatePaymentModes = (auth, payload, payment_mode_id) =>{
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve,reject) =>{
        axiosInstance.patch(`${APP_API_URL.PAYMENT_MODES}`,payload, {
            params: {
                mode_id: payment_mode_id
            }
        })
            .then((res) =>{
                resolve(res.data)
            })
            .catch((err) =>{
                reject(apiErrorMessage(err))
            })
    })
}

export const fetchMainAccounts = (auth) =>{
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve,reject) =>{
        axiosInstance.get(`${APP_API_URL.MAIN_ACCOUNTS}`)
            .then((res) =>{
                resolve(res.data)
            })
            .catch((err) =>{
                reject(apiErrorMessage(err))
            })
    })
}

export const createMainAccount = (auth, payload) =>{
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve,reject) =>{
        axiosInstance.post(`${APP_API_URL.MAIN_ACCOUNTS}`, payload)
            .then((res) =>{
                resolve(res.data)
            })
            .catch((err) =>{
                reject(apiErrorMessage(err))
            })
    })
}

export const updateMainAccount = (auth, payload, main_account_id) =>{
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve,reject) =>{
        axiosInstance.patch(`${APP_API_URL.MAIN_ACCOUNTS}${main_account_id}/`, payload)
            .then((res) =>{
                resolve(res.data)
            })
            .catch((err) =>{
                reject(apiErrorMessage(err))
            })
    })
}

export const fetchSubAccounts = (auth) =>{
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve,reject) =>{
        axiosInstance.get(`${APP_API_URL.SUB_ACCOUNTS}`)
            .then((res) =>{
                resolve(res.data)
            })
            .catch((err) =>{
                reject(apiErrorMessage(err))
            })
    })
}

export const createSubAccount = (auth, payload) =>{
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve,reject) =>{
        axiosInstance.post(`${APP_API_URL.SUB_ACCOUNTS}`, payload)
            .then((res) =>{
                resolve(res.data)
            })
            .catch((err) =>{
                reject(apiErrorMessage(err))
            })
    })
}

export const updateSubAccount = (auth, payload, sub_account_id) =>{
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve,reject) =>{
        axiosInstance.patch(`${APP_API_URL.SUB_ACCOUNTS}${sub_account_id}/`, payload)
            .then((res) =>{
                resolve(res.data)
            })
            .catch((err) =>{
                reject(apiErrorMessage(err))
            })
    })
}

export const getAccountingSummary = (auth, filters = {}) => {
    const axiosInstance = UseAxios(auth);
    let url = `${APP_API_URL.ACCOUNTING_SUMMARY}`;
    
    // Add query params if any
    const queryParams = new URLSearchParams(filters).toString();
    if (queryParams) {
        url += `?${queryParams}`;
    }

    return new Promise((resolve, reject) => {
        axiosInstance.get(url)
            .then((res) => {
                resolve(res.data);
            })
            .catch((err) => {
                reject(apiErrorMessage(err));
            });
    });
}