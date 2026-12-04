import { Link } from "react-router-dom";
import { Car, ShieldCheck, Globe2 } from "lucide-react";

export default function Footer() {
  return (
    <footer className="border-t border-slate-200 bg-[#0f294a] text-slate-300 dark:border-slate-800 dark:bg-slate-950">
      <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
        <div className="grid gap-8 md:grid-cols-4">
          <div className="md:col-span-2">
            <div className="flex items-center gap-2.5">
              <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-blue-600 text-white">
                <Car className="h-5 w-5" />
              </div>
              <span className="text-lg font-bold text-white">SmartPark</span>
            </div>
            <p className="mt-3 max-w-md text-sm text-slate-300">
              Find Your Space. Save Your Time. Cloud-powered smart parking occupancy monitoring,
              guidance, and online reservations engineered for modern smart cities.
            </p>
            <div className="mt-4 flex flex-wrap gap-4 text-xs text-blue-200">
              <span className="inline-flex items-center gap-1.5">
                <Globe2 className="h-4 w-4" /> Primary: ap-southeast-1 (Singapore)
              </span>
              <span className="inline-flex items-center gap-1.5">
                <ShieldCheck className="h-4 w-4" /> DR Target: ap-south-1 (Mumbai)
              </span>
            </div>
          </div>

          <div>
            <h4 className="text-sm font-semibold text-white">Platform</h4>
            <ul className="mt-3 space-y-2 text-sm">
              <li>
                <Link to="/find-parking" className="hover:text-white">
                  Find Parking
                </Link>
              </li>
              <li>
                <Link to="/register" className="hover:text-white">
                  Driver Registration
                </Link>
              </li>
              <li>
                <Link to="/login" className="hover:text-white">
                  Portal Sign In
                </Link>
              </li>
            </ul>
          </div>

          <div>
            <h4 className="text-sm font-semibold text-white">Architecture</h4>
            <ul className="mt-3 space-y-2 text-sm text-slate-300">
              <li>Near-Real-Time Sensor Polling</li>
              <li>Amazon RDS MySQL Persistence</li>
              <li>Two-Region Manual DR Ready</li>
              <li>Role-Based Security & JWT</li>
            </ul>
          </div>
        </div>

        <div className="mt-10 flex flex-col items-center justify-between gap-4 border-t border-white/10 pt-6 text-xs text-slate-400 sm:flex-row">
          <p>&copy; {new Date().getFullYear()} SmartPark Urban Infrastructure Platform.</p>
          <p>National Cloud Computing Smart-City Architecture</p>
        </div>
      </div>
    </footer>
  );
}
