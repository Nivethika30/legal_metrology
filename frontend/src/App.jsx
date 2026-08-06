import { Route, Routes } from "react-router-dom";
import Home from "./pages/Home";
import Result from "./pages/Result";
import About from "./pages/About";
import Rules from "./pages/Rules";
import Compliance from "./pages/Compliance";
import "./index.css";

export default function App() {
  return <Routes>
    <Route path="/" element={<Home />} />
    <Route path="/compliance" element={<Compliance />} />
    <Route path="/result" element={<Result />} />
    <Route path="/verification/:id" element={<Result />} />
    <Route path="/rules" element={<Rules />} />
    <Route path="/about" element={<About />} />
  </Routes>;
}
