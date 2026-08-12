import { NavLink } from "react-router-dom";

export default function Navbar() {
  return (
    <nav className="flex items-center justify-between px-8 py-4 bg-gray-950 border-b border-gray-800">
      <span className="text-white font-bold text-lg">🔬 GroundTruth</span>
      <div className="flex gap-6">
        <NavLink to="/" end className={({ isActive }) =>
          isActive ? "text-indigo-400 font-semibold" : "text-gray-400 hover:text-white"
        }>Research</NavLink>
        <NavLink to="/history" className={({ isActive }) =>
          isActive ? "text-indigo-400 font-semibold" : "text-gray-400 hover:text-white"
        }>History</NavLink>
      </div>
    </nav>
  );
}