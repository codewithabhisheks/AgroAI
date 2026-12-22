"use client";

import Link from "next/link";
import {
  Bell,
  BookOpen,
  Camera,
  ChevronRight,
  Home,
  Leaf,
  MessageCircle,
  User,
} from "lucide-react";

export default function DashboardPage() {
  return (
    <main className="min-h-screen bg-[#f5f8f3] pb-24">
      <div className="mx-auto min-h-screen w-full max-w-md">

        {/* HEADER */}
        <header className="flex items-center justify-between px-5 pb-5 pt-7">
          <div>
            <p className="text-sm text-gray-500">
              Welcome back 👋
            </p>

            <h1 className="mt-1 text-2xl font-bold text-gray-900">
              Kisan AI AgroCare
            </h1>

            <p className="mt-1 text-xs text-gray-500">
              Your Smart Agriculture Doctor
            </p>
          </div>

          <button
            className="flex h-11 w-11 items-center justify-center rounded-full bg-white shadow-sm"
            aria-label="Notifications"
          >
            <Bell size={21} className="text-[#176b3a]" />
          </button>
        </header>

        {/* PLANT DOCTOR */}
        <section className="mx-5 overflow-hidden rounded-[28px] bg-[#176b3a] p-6 text-white shadow-lg">

          <div className="flex items-start justify-between">

            <div>
              <div className="flex items-center gap-2">
                <Leaf size={18} />
                <span className="text-sm font-medium text-green-100">
                  AI Agriculture Doctor
                </span>
              </div>

              <h2 className="mt-5 text-2xl font-bold">
                How can I help?
              </h2>

              <p className="mt-2 max-w-[230px] text-sm leading-6 text-green-100">
                Ask about your crop, disease, pest, soil or farming problem.
              </p>
            </div>

            <div className="flex h-16 w-16 items-center justify-center rounded-full bg-white/15">
              <MessageCircle size={30} />
            </div>

          </div>

          <Link
  href="/plant-doctor"
            className="mt-6 flex items-center justify-center gap-2 rounded-2xl bg-white py-4 font-bold text-[#176b3a] transition active:scale-[0.98]"
          >
            <MessageCircle size={19} />
            Chat with Kisan AI
            <ChevronRight size={18} />
          </Link>

        </section>

        {/* MAIN SERVICES */}
        <section className="px-5 pt-8">

          <div className="flex items-center justify-between">
            <h2 className="text-lg font-bold text-gray-900">
              What do you need?
            </h2>

            <span className="text-xs font-medium text-[#176b3a]">
              AI Powered
            </span>
          </div>

          <div className="mt-4 grid grid-cols-2 gap-4">

            {/* DIAGNOSIS */}
            <Link
              href="/diagnosis"
              className="rounded-[25px] border border-gray-100 bg-white p-5 shadow-sm transition active:scale-[0.98]"
            >
              <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[#e7f4eb] text-[#176b3a]">
                <Camera size={25} />
              </div>

              <h3 className="mt-4 font-bold text-gray-900">
                Crop Diagnosis
              </h3>

              <p className="mt-2 text-xs leading-5 text-gray-500">
                Take or upload a crop photo to identify possible diseases.
              </p>

              <div className="mt-4 flex items-center text-xs font-bold text-[#176b3a]">
                Diagnose
                <ChevronRight size={15} />
              </div>
            </Link>

            {/* KNOWLEDGE */}
            <Link
              href="/knowledge"
              className="rounded-[25px] border border-gray-100 bg-white p-5 shadow-sm transition active:scale-[0.98]"
            >
              <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[#e7f4eb] text-[#176b3a]">
                <BookOpen size={25} />
              </div>

              <h3 className="mt-4 font-bold text-gray-900">
                Crop Knowledge
              </h3>

              <p className="mt-2 text-xs leading-5 text-gray-500">
                Learn about crops, diseases, pests and better farming.
              </p>

              <div className="mt-4 flex items-center text-xs font-bold text-[#176b3a]">
                Explore
                <ChevronRight size={15} />
              </div>
            </Link>

          </div>
        </section>

        {/* QUICK ACTIONS */}
        <section className="px-5 pt-7">

          <h2 className="text-lg font-bold text-gray-900">
            Quick Actions
          </h2>

          <div className="mt-4 grid grid-cols-3 gap-3">

            <QuickAction icon="🌱" title="Crop guide" href="/knowledge" />

            <QuickAction icon="🌦️" title="Crop planner" href="/knowledge" />

            <QuickAction icon="💡" title="Tips" href="#farming-tip" />

          </div>
        </section>

        {/* FARMING TIP */}
        <section id="farming-tip" className="mx-5 mt-7 rounded-[25px] bg-white p-5 shadow-sm">

          <div className="flex gap-4">

            <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-[#e7f4eb]">
              💡
            </div>

            <div>
              <p className="text-xs font-bold uppercase tracking-wide text-[#176b3a]">
                Today&apos;s Farming Tip
              </p>

              <p className="mt-2 text-sm leading-6 text-gray-600">
                Check your crops regularly for early signs of disease or pest
                damage. Early action can help protect your harvest.
              </p>
            </div>

          </div>

        </section>

      </div>

      {/* BOTTOM NAVIGATION */}
      <BottomNavigation />

    </main>
  );
}


/* QUICK ACTION */

function QuickAction({
  icon,
  title,
  href,
}: {
  icon: string;
  title: string;
  href: string;
}) {
  return (
    <Link href={href} className="flex flex-col items-center justify-center rounded-2xl bg-white p-4 shadow-sm transition hover:bg-green-50">
      <span className="text-2xl">
        {icon}
      </span>

      <span className="mt-2 text-xs font-semibold text-gray-600">
        {title}
      </span>
    </Link>
  );
}


/* BOTTOM NAVIGATION */

function BottomNavigation() {
  return (
    <nav className="fixed bottom-0 left-0 z-50 w-full border-t border-gray-200 bg-white/95 backdrop-blur">

      <div className="mx-auto flex max-w-md items-center justify-around px-2 py-2">

        <NavItem
          href="/dashboard"
          icon={<Home size={21} />}
          label="Home"
          active
        />

        <NavItem
          href="/history"
          icon={<BookOpen size={21} />}
          label="History"
        />

        <NavItem
          href="/knowledge"
          icon={<Leaf size={21} />}
          label="Knowledge"
        />

        <NavItem
          href="/profile"
          icon={<User size={21} />}
          label="Profile"
        />

      </div>

    </nav>
  );
}


/* NAV ITEM */

function NavItem({
  href,
  icon,
  label,
  active = false,
}: {
  href: string;
  icon: React.ReactNode;
  label: string;
  active?: boolean;
}) {
  return (
    <Link
      href={href}
      className={`flex min-w-[70px] flex-col items-center gap-1 rounded-xl px-3 py-2 text-xs font-semibold transition ${
        active
          ? "bg-[#e7f4eb] text-[#176b3a]"
          : "text-gray-500"
      }`}
    >
      {icon}

      <span>{label}</span>
    </Link>
  );
}
