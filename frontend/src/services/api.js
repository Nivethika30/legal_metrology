import axios from "axios";

const api = axios.create({

    // Vite forwards /api requests to the FastAPI server during development.
    // Keeping this relative avoids host and CORS mismatches in the browser.
    baseURL: "/api",

    // The server performs scraping and OCR synchronously. Fail clearly rather
    // than leaving the verification screen loading forever.
    // Scraping a listing and scanning its complete package gallery can take
    // several minutes; keep the request under the product's five-minute SLA.
    timeout: 290000,

    headers: {

        "Content-Type": "application/json"

    }

});

export default api;
