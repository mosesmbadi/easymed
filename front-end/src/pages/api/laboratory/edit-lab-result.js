import { API_URL, API_METHODS } from "@/assets/api-endpoints";
import { backendAxiosInstance } from "@/assets/backend-axios-instance";

// Edit an entered lab result: body is { id, result, reason }.
export default async function handler(req, res) {
    if (req.method !== API_METHODS.POST) {
        res.status(405).json({ message: 'Method not allowed' });
        return;
    }
    if (!req.headers?.authorization) {
        res.status(401).send('Unauthorized');
        return;
    }
    const config = {
        headers: {
            'Authorization': req.headers.authorization,
        }
    };
    const { id, ...body } = req.body || {};
    if (!id) {
        res.status(400).json({ error: 'Result id is required' });
        return;
    }
    try {
        const response = await backendAxiosInstance.post(
            `${API_URL.FETCH_LAB_TEST_REQUEST_PANELS}${id}/edit-result/`, body, config);
        res.status(200).json(response.data);
    } catch (e) {
        res.status(e.response?.status ?? 500).json(e.response?.data || { error: e.message });
    }
}
