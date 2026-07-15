import { useState } from "react";
import API from "../services/api";
import "../styles/URLInput.css";

function URLInput({ setResult }) {

    const [url, setUrl] = useState("");

    const uploadURL = async () => {

        if (!url.trim()) {
            alert("Please enter a product URL");
            return;
        }

        try {

            const response = await API.post("/upload-url", {
                url: url
            });

            setResult(response.data);

        } catch (err) {

            console.log(err);

            setResult({
                message: "Unable to connect to backend."
            });

        }

    };

    return (

        <div className="url-box">

            <input
                type="text"
                placeholder="Paste Product URL"
                value={url}
                onChange={(e) => setUrl(e.target.value)}
            />

            <button onClick={uploadURL}>
                Analyze Product
            </button>

        </div>

    );

}

export default URLInput;