import { useState, useEffect } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { ShieldCheck } from "lucide-react";
import { authService } from "../../services/authService";
import { extractErrorMessage } from "../../services/api";
import { useAuth } from "../../context/AuthContext";
import { useToast } from "../../context/ToastContext";
import Button from "../../components/common/Button";
import PublicNavbar from "../../components/layout/PublicNavbar";

export default function VerifyOtpPage() {
  const [searchParams] = useSearchParams();
  const [email, setEmail] = useState(searchParams.get("email") || "");
  const [otp, setOtp] = useState("");
  const [cooldown, setCooldown] = useState(0);
  const [submitting, setSubmitting] = useState(false);
  const { setSession } = useAuth();
  const { addToast } = useToast();
  const navigate = useNavigate();

  useEffect(() => {
    if (cooldown <= 0) return;
    const t = setTimeout(() => setCooldown((c) => c - 1), 1000);
    return () => clearTimeout(t);
  }, [cooldown]);

  const handleVerify = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      const res = await authService.verifyEmail({ email: email.trim(), otp: otp.trim() });
      const { user, access_token, refresh_token } = res.data;
      setSession(user, access_token, refresh_token);
      addToast("Email verified! Welcome to SmartPark.", "success");
      navigate("/driver");
    } catch (err) {
      addToast(extractErrorMessage(err, "OTP verification failed."), "error");
    } finally {
      setSubmitting(false);
    }
  };

  const handleResend = async () => {
    try {
      await authService.resendOtp({ email: email.trim(), purpose: "registration" });
      addToast("Verification code sent if eligible.", "info");
      setCooldown(60);
    } catch (err) {
      addToast(extractErrorMessage(err, "Could not resend OTP."), "error");
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950">
      <PublicNavbar />
      <div className="mx-auto max-w-md px-4 py-14">
        <div className="rounded-2xl border border-slate-200 bg-white p-8 shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <div className="text-center">
            <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-emerald-600 text-white">
              <ShieldCheck className="h-6 w-6" />
            </div>
            <h1 className="mt-4 text-2xl font-bold text-slate-900 dark:text-white">
              Verify Your Email
            </h1>
            <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
              Enter the 6-digit OTP sent to your email address (valid for 5 minutes).
            </p>
          </div>

          <form onSubmit={handleVerify} className="mt-6 space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300">
                Email Address
              </label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-blue-500 focus:outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-white"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300">
                6-Digit OTP Code
              </label>
              <input
                type="text"
                required
                maxLength={6}
                value={otp}
                onChange={(e) => setOtp(e.target.value.replace(/\D/g, ""))}
                placeholder="123456"
                className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-center text-lg font-bold tracking-[0.4em] focus:border-blue-500 focus:outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-white"
              />
            </div>

            <Button type="submit" loading={submitting} className="w-full" size="lg">
              Verify & Continue
            </Button>
          </form>

          <div className="mt-5 text-center">
            <button
              type="button"
              disabled={cooldown > 0}
              onClick={handleResend}
              className="text-xs font-semibold text-blue-600 hover:underline disabled:text-slate-400"
            >
              {cooldown > 0 ? `Resend available in ${cooldown}s` : "Resend verification code"}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
