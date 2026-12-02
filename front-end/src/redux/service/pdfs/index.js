import axios from "axios";
import { APP_API_URL } from "@/assets/api-endpoints";
import UseAxios from "@/assets/hooks/use-axios";
import { apiErrorMessage } from "@/assets/api-error";

export const downloadPDF = (item_id, item_name, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance
            .get(`${APP_API_URL.DOWNLOAD_PDF}`, {
                params: { item_id, item_name },
                responseType: 'arraybuffer'
            })
            .then((res) => {
                const blob = new Blob([res.data], { type: 'application/pdf' });
                const url = URL.createObjectURL(blob);
                resolve({ url });
            })
            .catch((err) => {
                reject(apiErrorMessage(err));
            });
    });
};

export const downloadResultPDF = (item_id, item_name, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance
            .get(`${APP_API_URL.DOWNLOAD_RESULT_PDF}`, {
                params: { item_id, item_name },
                responseType: 'arraybuffer'
            })
            .then((res) => {
                const blob = new Blob([res.data], { type: 'application/pdf' });
                const url = URL.createObjectURL(blob);
                resolve({ url });
            })
            .catch((err) => {
                // The error body arrives as bytes (responseType); decode it so
                // the reason, e.g. "No approved results to print yet.", shows.
                const data = err?.response?.data;
                if (data instanceof ArrayBuffer) {
                    try {
                        err.response.data = JSON.parse(new TextDecoder().decode(data));
                    } catch (_) { /* not JSON */ }
                }
                reject(apiErrorMessage(err));
            });
    });
};

export const saleByDateRangePdf = () => {
    return new Promise((resolve, reject) => {
        axios.get(`${APP_API_URL.SALE_BY_DATE_RANGE_PDF}`)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const saleByDateRangeAndItemPdf = () => {
    return new Promise((resolve, reject) => {
        axios.get(`${APP_API_URL.SALE_BY_DATE_RANGE_AND_ITEM_PDF}`)
            .then((res) => {
                resolve(res.data)
            })
            .catch((err) => {
                reject(apiErrorMessage(err))
            })
    })
}

export const downloadLabReportPDF = (type, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance
            .get(`${APP_API_URL.LAB_REPORT_PDF}`, {
                params: { type },
                responseType: 'arraybuffer'
            })
            .then((res) => {
                const blob = new Blob([res.data], { type: 'application/pdf' });
                const url = URL.createObjectURL(blob);
                resolve({ url });
            })
            .catch((err) => {
                reject(apiErrorMessage(err));
            });
    });
};

export const downloadPharmacyReportPDF = (type, auth) => {
    const axiosInstance = UseAxios(auth);
    return new Promise((resolve, reject) => {
        axiosInstance
            .get(`${APP_API_URL.PRINT_PHARMACY_REPORT}`, {
                params: { type },
                responseType: 'arraybuffer'
            })
            .then((res) => {
                const blob = new Blob([res.data], { type: 'application/pdf' });
                const url = URL.createObjectURL(blob);
                resolve({ url });
            })
            .catch((err) => {
                reject(apiErrorMessage(err));
            });
    });
};