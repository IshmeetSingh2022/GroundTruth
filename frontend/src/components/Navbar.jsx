import { NavLink, useNavigate } from "react-router-dom";
import { removeToken } from "../api";

export default function Navbar() {
  const navigate = useNavigate();

  const handleLogout = () => {
    removeToken();
    navigate("/login");
  };

  return (
    <nav className="flex items-center justify-between px-8 py-4 bg-gray-950 border-b border-gray-800">
      <span className="text-white font-bold text-lg">🔬 GroundTruth</span>
      <div className="flex gap-6 items-center">
        <NavLink to="/" end className={({ isActive }) =>
          isActive ? "text-indigo-400 font-semibold" : "text-gray-400 hover:text-white"
        }>Research</NavLink>
        <NavLink to="/history" className={({ isActive }) =>
          isActive ? "text-indigo-400 font-semibold" : "text-gray-400 hover:text-white"
        }>History</NavLink>
        <button
          onClick={handleLogout}
          className="text-gray-400 hover:text-red-400 transition-colors text-sm"
        >
          Logout
        </button>
      </div>
    </nav>
  );
}