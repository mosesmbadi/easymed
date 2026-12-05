import { API_URL, API_METHODS } from "@/assets/api-endpoints";
import { backendAxiosInstance } from "@/assets/backend-axios-instance";

// A patient's past clinical notes, referrals or prescriptions.
export default async function handler(req, res) {
    if (req.method !== API_METHODS.GET) {
        res.status(404).json({ message: 'path not found!' });
        return;
    }
    try {
        const { patient_id, kind } = req.query;
        const config = {
            headers: { 'Authorization': req.headers.authorization },
            params: { kind },
        };
        await backendAxiosInstance.get(`${API_URL.PATIENT_RECORDS}${patient_id}/`, config)
            .then(response => {
                res.status(200).json(response.data);
            })
            .catch(e => {
                res.status(e.response?.status ?? 500).json(e.response?.data)
            });
    } catch (e) {
        res.status(500).json(e.message);
    }
}
