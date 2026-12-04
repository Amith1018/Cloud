import { Link } from "react-router-dom";
import { ShieldAlert } from "lucide-react";
import Button from "../../components/common/Button";

export default function UnauthorizedPage() {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-slate-50 px-4 text-center dark:bg-slate-950">
      <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-red-100 text-red-600 dark:bg-red-950 dark:text-red-400">
        <ShieldAlert className="h-8 w-8" />
      </div>
      <h1 className="mt-4 text-2xl font-bold text-slate-900 dark:text-white">Access Restricted</h1>
      <p className="mt-2 max-w-md text-sm text-slate-500">
        Your account role does not have permission to open this dashboard.
      </p>
      <Link to="/" className="mt-6">
        <Button>Back to SmartPark</Button>
      </Link>
    </div>
  );
}
