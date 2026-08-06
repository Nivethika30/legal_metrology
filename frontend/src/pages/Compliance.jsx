import AppShell from "../components/AppShell";
import UploadCard from "../components/UploadCard";
import "../styles/Dashboard.css";

export default function Compliance() {
  return <AppShell><div className="dashboard-page compliance-start-page"><section className="welcome"><span className="eyebrow">New verification</span><h1>Start a compliance assessment.</h1><p>Submit one product listing to extract declarations, inspect package-label evidence, and apply the matching Legal Metrology rules.</p></section><UploadCard /><section className="compliance-process"><article><span>1</span><h2>Product analysis</h2><p>The listing and available product images are collected and prepared for evidence extraction.</p></article><article><span>2</span><h2>Declaration matching</h2><p>Listing and OCR values are compared with source-level provenance retained for review.</p></article><article><span>3</span><h2>Rule assessment</h2><p>Only the rules selected for the detected category are evaluated in the final report.</p></article></section></div></AppShell>;
}
