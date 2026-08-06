import { Link, useLocation } from "react-router-dom";
import "../styles/Navbar.css";

function Navbar() {
    const location = useLocation();

    return (
        <nav className="navbar">
            <div className="navbar-logo">
                <h2>Legal Metrology Checker</h2>
            </div>

            <ul className="navbar-links">
                <li>
                    <Link
                        to="/"
                        className={location.pathname === "/" ? "active" : ""}
                    >
                        Home
                    </Link>
                </li>

                <li>
                    <Link
                        to="/about"
                        className={location.pathname === "/about" ? "active" : ""}
                    >
                        About
                    </Link>
                </li>
            </ul>
        </nav>
    );
}

export default Navbar;