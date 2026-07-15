import { useState } from "react";

import Header from "../components/Header";
import URLInput from "../components/URLInput";
import ResultCard from "../components/ResultCard";

import "../styles/Home.css";

function Home() {

    const [result, setResult] = useState(null);

    return (

        <div className="home">

            <Header />

            <URLInput setResult={setResult} />

            <ResultCard result={result} />

        </div>

    );

}

export default Home;