import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  Activity,
  ArrowRight,
  BarChart3,
  BellRing,
  Car,
  CheckCircle2,
  Clock,
  Cloud,
  Cpu,
  Fuel,
  Lock,
  Mail,
  MapPin,
  Radio,
  Search,
  ShieldCheck,
} from "lucide-react";
import PublicNavbar from "../../components/layout/PublicNavbar";
import Footer from "../../components/layout/Footer";
import Button from "../../components/common/Button";
import ParkingAreaCard from "../../components/parking/ParkingAreaCard";
import { CardSkeleton } from "../../components/common/Skeleton";
import { usePolling } from "../../hooks/usePolling";
import { parkingService } from "../../services/parkingService";
import { useToast } from "../../context/ToastContext";

export default function HomePage() {
  const [searchQuery, setSearchQuery] = useState("");
  const [contactForm, setContactForm] = useState({ name: "", email: "", message: "" });
  const navigate = useNavigate();
  const { addToast } = useToast();

  const { data: availData, loading, error, lastUpdated } = usePolling(
    () => parkingService.getAvailability(),
    5000
  );

  const summary = availData?.data?.summary;
  const previewAreas = (availData?.data?.areas || []).slice(0, 3);

  const handleHeroSearch = (e) => {
    e.preventDefault();
    navigate(
      searchQuery.trim()
        ? `/find-parking?search=${encodeURIComponent(searchQuery.trim())}`
        : "/find-parking"
    );
  };

  const handleContactSubmit = (e) => {
    e.preventDefault();
    addToast("Thank you for contacting SmartPark Urban Support.", "success", "Inquiry Recorded");
    setContactForm({ name: "", email: "", message: "" });
  };

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950">
      <PublicNavbar />

      {/* Hero Section */}
      <section className="relative overflow-hidden bg-gradient-to-br from-[#0f294a] via-[#133b6e] to-blue-700 text-white">
        <div className="mx-auto grid max-w-7xl items-center gap-12 px-4 py-16 sm:px-6 lg:grid-cols-2 lg:px-8 lg:py-24">
          <div>
            <div className="inline-flex items-center gap-2 rounded-full border border-blue-400/30 bg-white/10 px-3.5 py-1 text-xs font-medium text-blue-100">
              <span className="h-2 w-2 animate-pulse rounded-full bg-emerald-400" />
              Smart-City Cloud Parking Platform &bull; Near-Real-Time Guidance
            </div>

            <h1 className="mt-5 text-4xl font-extrabold tracking-tight sm:text-5xl lg:text-[52px] lg:leading-[1.1]">
              Find Parking Faster. <span className="text-emerald-300">Drive Smarter.</span>
            </h1>

            <p className="mt-5 max-w-xl text-base leading-relaxed text-blue-100 sm:text-lg">
              Eliminate circling city blocks, reduce fuel waste, and reserve verified parking bays
              powered by continuous occupancy sensors and cloud-native infrastructure.
            </p>

            {/* Search Bar */}
            <form
              onSubmit={handleHeroSearch}
              className="mt-8 flex flex-col gap-2 rounded-2xl bg-white p-2 shadow-xl sm:flex-row"
            >
              <div className="relative flex-1">
                <Search className="absolute top-1/2 left-3.5 h-5 w-5 -translate-y-1/2 text-slate-400" />
                <input
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="Search destination, hub name, or street..."
                  className="w-full rounded-xl py-3 pr-4 pl-11 text-sm text-slate-900 placeholder-slate-400 focus:outline-none"
                />
              </div>
              <Button type="submit" size="lg" className="rounded-xl px-6">
                Find Parking <ArrowRight className="h-4 w-4" />
              </Button>
            </form>

            <div className="mt-6 flex flex-wrap items-center gap-6 text-xs text-blue-100">
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4 text-emerald-400" /> 5-Second Live Polling
              </span>
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4 text-emerald-400" /> Instant Bay Reservations
              </span>
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4 text-emerald-400" /> Email OTP Verified Accounts
              </span>
            </div>
          </div>

          {/* Custom Smart Parking Illustration */}
          <div className="relative">
            <div className="rounded-3xl border border-white/15 bg-white/10 p-6 backdrop-blur-md shadow-2xl">
              <div className="flex items-center justify-between border-b border-white/10 pb-4">
                <div>
                  <p className="text-xs font-medium text-blue-200">Live Occupancy Telemetry</p>
                  <p className="text-lg font-bold text-white">City Parking Network</p>
                </div>
                <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-500/20 px-3 py-1 text-xs font-semibold text-emerald-300">
                  <Activity className="h-3.5 w-3.5" />
                  {error ? "Reconnecting" : "Live Sync"}
                </span>
              </div>

              {/* Visual Bay Diagram */}
              <div className="mt-5 grid grid-cols-4 gap-3">
                {[
                  { code: "A-01", state: "available" },
                  { code: "A-02", state: "occupied" },
                  { code: "A-03", state: "available" },
                  { code: "A-04", state: "reserved" },
                  { code: "B-01", state: "occupied" },
                  { code: "B-02", state: "available" },
                  { code: "B-03", state: "available" },
                  { code: "B-04", state: "occupied" },
                ].map((bay) => (
                  <div
                    key={bay.code}
                    className={`flex flex-col items-center justify-center rounded-xl border p-3 text-center ${
                      bay.state === "available"
                        ? "border-emerald-400/50 bg-emerald-500/20 text-emerald-200"
                        : bay.state === "reserved"
                        ? "border-amber-400/50 bg-amber-500/20 text-amber-200"
                        : "border-red-400/40 bg-red-500/20 text-red-200"
                    }`}
                  >
                    <Car className="h-5 w-5" />
                    <span className="mt-1 text-xs font-bold">{bay.code}</span>
                    <span className="text-[10px] capitalize opacity-80">{bay.state}</span>
                  </div>
                ))}
              </div>

              <div className="mt-5 grid grid-cols-3 gap-3 rounded-2xl bg-slate-950/40 p-4 text-center">
                <div>
                  <p className="text-xs text-blue-200">Active Hubs</p>
                  <p className="text-xl font-bold text-white">
                    {summary ? summary.total_areas : "—"}
                  </p>
                </div>
                <div>
                  <p className="text-xs text-emerald-300">Available Now</p>
                  <p className="text-xl font-bold text-emerald-300">
                    {summary ? summary.available_slots : "—"}
                  </p>
                </div>
                <div>
                  <p className="text-xs text-blue-200">Total Monitored</p>
                  <p className="text-xl font-bold text-white">
                    {summary ? summary.total_slots : "—"}
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Live Availability Preview */}
      <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
          <div>
            <span className="text-xs font-bold tracking-wider text-blue-600 uppercase">
              Near-Real-Time Feed
            </span>
            <h2 className="mt-1 text-3xl font-bold text-slate-900 dark:text-white">
              Live Parking Availability Preview
            </h2>
            <p className="mt-2 text-sm text-slate-600 dark:text-slate-400">
              Updated automatically every 5 seconds from registered occupancy sensors.
              {lastUpdated && ` Last synced: ${lastUpdated.toLocaleTimeString()}`}
            </p>
          </div>
          <Link
            to="/find-parking"
            className="inline-flex items-center gap-1.5 text-sm font-semibold text-blue-600 hover:text-blue-700"
          >
            View all parking areas <ArrowRight className="h-4 w-4" />
          </Link>
        </div>

        <div className="mt-8 grid gap-6 md:grid-cols-3">
          {loading ? (
            <>
              <CardSkeleton />
              <CardSkeleton />
              <CardSkeleton />
            </>
          ) : previewAreas.length > 0 ? (
            previewAreas.map((area) => <ParkingAreaCard key={area.id} area={area} />)
          ) : (
            <div className="col-span-3 rounded-2xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500 dark:border-slate-800 dark:bg-slate-900">
              Start the backend API and seed parking data to inspect live locations.
            </div>
          )}
        </div>
      </section>

      {/* How SmartPark Works */}
      <section id="how-it-works" className="border-y border-slate-200 bg-white py-16 dark:border-slate-800 dark:bg-slate-900/60">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="text-center">
            <span className="text-xs font-bold tracking-wider text-blue-600 uppercase">
              End-to-End Workflow
            </span>
            <h2 className="mt-2 text-3xl font-bold text-slate-900 dark:text-white">
              How SmartPark Works
            </h2>
          </div>

          <div className="mt-12 grid gap-8 md:grid-cols-4">
            {[
              {
                step: "01",
                icon: Radio,
                title: "Sensor Detection",
                desc: "IoT bay sensors emit authenticated JSON occupancy events whenever vehicles arrive or depart.",
              },
              {
                step: "02",
                icon: Cloud,
                title: "Cloud Ingestion",
                desc: "Flask REST APIs behind an AWS Application Load Balancer validate events and commit transactions to RDS MySQL.",
              },
              {
                step: "03",
                icon: MapPin,
                title: "Driver Guidance",
                desc: "Drivers inspect live green/red/yellow bay maps updated continuously via 5-second REST polling.",
              },
              {
                step: "04",
                icon: BellRing,
                title: "Verified Booking",
                desc: "Drivers lock in an available slot without double-booking and receive instant email confirmations.",
              },
            ].map((item) => {
              const Icon = item.icon;
              return (
                <div
                  key={item.step}
                  className="rounded-2xl border border-slate-200 bg-slate-50 p-6 dark:border-slate-800 dark:bg-slate-900"
                >
                  <div className="flex items-center justify-between">
                    <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-blue-600 text-white">
                      <Icon className="h-5 w-5" />
                    </div>
                    <span className="text-2xl font-extrabold text-slate-300 dark:text-slate-700">
                      {item.step}
                    </span>
                  </div>
                  <h3 className="mt-4 text-lg font-bold text-slate-900 dark:text-white">
                    {item.title}
                  </h3>
                  <p className="mt-2 text-sm text-slate-600 dark:text-slate-400">{item.desc}</p>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* Benefits & Features */}
      <section id="features" className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
        <div className="grid gap-12 lg:grid-cols-2 lg:items-center">
          <div>
            <span className="text-xs font-bold tracking-wider text-emerald-600 uppercase">
              Urban Sustainability & Efficiency
            </span>
            <h2 className="mt-2 text-3xl font-bold text-slate-900 dark:text-white">
              Built for Drivers, Operators & City Administrators
            </h2>
            <p className="mt-4 text-sm leading-relaxed text-slate-600 dark:text-slate-400">
              In high-density districts, searching for parking causes congestion, wasted fuel, and
              unpredictable delays. SmartPark unifies real-time slot monitoring, overlap-proof
              reservations, and operational telemetry in one cohesive platform.
            </p>

            <div className="mt-8 grid gap-4 sm:grid-cols-2">
              {[
                { icon: Fuel, title: "Lower Fuel & Emissions", text: "Direct drivers straight to open bays." },
                { icon: Clock, title: "Save Commute Time", text: "Pre-book verified spaces before departure." },
                { icon: Lock, title: "Zero Double-Booking", text: "Transactional MySQL slot locking." },
                { icon: BarChart3, title: "Data-Driven Planning", text: "Peak-hour trends & CSV reporting." },
              ].map((b) => {
                const Icon = b.icon;
                return (
                  <div key={b.title} className="flex items-start gap-3">
                    <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300">
                      <Icon className="h-4 w-4" />
                    </div>
                    <div>
                      <h4 className="text-sm font-bold text-slate-900 dark:text-white">{b.title}</h4>
                      <p className="text-xs text-slate-500 dark:text-slate-400">{b.text}</p>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            {[
              {
                icon: Cpu,
                title: "Duplicate & Stale Event Defense",
                desc: "Unique event IDs, sensor API keys, slot ownership checks, and stale-timestamp rejection.",
              },
              {
                icon: ShieldCheck,
                title: "Multi-Role Access Control",
                desc: "Separate Admin, Operator, and Driver portals protected by JWT and backend RBAC.",
              },
              {
                icon: Mail,
                title: "Direct Gmail SMTP OTP & Alerts",
                desc: "6-digit hashed OTPs with 5-minute expiry, cooldowns, and TLS SMTP alerts sent directly from EC2.",
              },
              {
                icon: Cloud,
                title: "Two-Region DR Ready",
                desc: "Designed for Singapore (ap-southeast-1) primary and Mumbai (ap-south-1) manual recovery.",
              },
            ].map((f) => {
              const Icon = f.icon;
              return (
                <div
                  key={f.title}
                  className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900"
                >
                  <Icon className="h-6 w-6 text-blue-600" />
                  <h3 className="mt-3 text-base font-bold text-slate-900 dark:text-white">
                    {f.title}
                  </h3>
                  <p className="mt-1.5 text-xs leading-relaxed text-slate-500 dark:text-slate-400">
                    {f.desc}
                  </p>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* About & Contact */}
      <section id="contact" className="border-t border-slate-200 bg-white py-16 dark:border-slate-800 dark:bg-slate-900/50">
        <div className="mx-auto grid max-w-7xl gap-10 px-4 sm:px-6 lg:grid-cols-2 lg:px-8">
          <div>
            <span className="text-xs font-bold tracking-wider text-blue-600 uppercase">
              About SmartPark
            </span>
            <h2 className="mt-2 text-3xl font-bold text-slate-900 dark:text-white">
              Cloud-Native Urban Parking Infrastructure
            </h2>
            <p className="mt-4 text-sm leading-relaxed text-slate-600 dark:text-slate-400">
              SmartPark is engineered with React, Flask, and Amazon RDS MySQL, adhering to strict
              AWS architectural boundaries—using VPC isolation, Application Load Balancer, EC2 Auto
              Scaling, S3 static hosting, direct Gmail SMTP from EC2, and CloudWatch monitoring without unapproved
              managed streaming dependencies.
            </p>
            <div className="mt-6 grid grid-cols-2 gap-4 rounded-2xl bg-slate-50 p-5 dark:bg-slate-800/60">
              <div>
                <p className="text-xs text-slate-500">Primary Region</p>
                <p className="text-sm font-bold text-slate-900 dark:text-white">
                  ap-southeast-1 (Singapore)
                </p>
              </div>
              <div>
                <p className="text-xs text-slate-500">DR Target Region</p>
                <p className="text-sm font-bold text-slate-900 dark:text-white">
                  ap-south-1 (Mumbai)
                </p>
              </div>
            </div>
          </div>

          <form
            onSubmit={handleContactSubmit}
            className="rounded-2xl border border-slate-200 bg-slate-50 p-6 dark:border-slate-800 dark:bg-slate-900"
          >
            <h3 className="text-lg font-bold text-slate-900 dark:text-white">
              Contact SmartPark Operations
            </h3>
            <p className="mt-1 text-xs text-slate-500">
              Questions about municipal deployments or operator onboarding?
            </p>
            <div className="mt-4 space-y-3">
              <input
                type="text"
                required
                value={contactForm.name}
                onChange={(e) => setContactForm({ ...contactForm, name: e.target.value })}
                placeholder="Your Name"
                className="w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm focus:border-blue-500 focus:outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-white"
              />
              <input
                type="email"
                required
                value={contactForm.email}
                onChange={(e) => setContactForm({ ...contactForm, email: e.target.value })}
                placeholder="Email Address"
                className="w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm focus:border-blue-500 focus:outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-white"
              />
              <textarea
                rows={3}
                required
                value={contactForm.message}
                onChange={(e) => setContactForm({ ...contactForm, message: e.target.value })}
                placeholder="How can we help?"
                className="w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm focus:border-blue-500 focus:outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-white"
              />
              <Button type="submit" className="w-full">
                Send Inquiry
              </Button>
            </div>
          </form>
        </div>
      </section>

      <Footer />
    </div>
  );
}
