import axios from "axios";

const api = axios.create({
    // เปลี่ยนเลข IP ตรงนี้ให้เป็นเครื่อง Backend
    baseURL: 'http://172.20.10.6:8000', 
    headers: {
        'Content-Type': 'application/json'
    }
});

export default api;
