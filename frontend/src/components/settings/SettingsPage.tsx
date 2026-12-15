import { LogOut, ShieldCheck } from "lucide-react";

import { useAuth } from "../auth/AuthGate";

function SettingsPage() {
  const { user, logout } = useAuth();

  const initials = (user?.name || "U")
    .split(" ")
    .map((part) => part[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();

  return (
    <div className="mx-auto max-w-3xl space-y-6 p-5 md:p-8">
      <div>
        <h1 className="text-2xl font-bold text-white">Settings</h1>
        <p className="mt-2 text-sm text-slate-400">
          Manage your account and session.
        </p>
      </div>

      <section className="rounded-2xl border border-slate-800 bg-[#0D1422] p-5 md:p-7">
        <h2 className="mb-5 font-semibold text-white">Account</h2>

        <div className="flex items-center gap-4">
          {user?.picture ? (
            <img
              src={user.picture}
              alt="Profile"
              className="h-16 w-16 rounded-full object-cover"
            />
          ) : (
            <div className="flex h-16 w-16 items-center justify-center rounded-full bg-blue-600 text-xl font-semibold text-white">
              {initials}
            </div>
          )}

          <div className="min-w-0">
            <p className="truncate text-lg font-semibold text-white">
              {user?.name || "InsightFlow User"}
            </p>
            <p className="truncate text-sm text-slate-400">
              {user?.email}
            </p>
          </div>
        </div>

        <div className="mt-6 flex items-center gap-2 text-sm text-slate-400">
          <ShieldCheck size={17} className="text-green-400" />
          Signed in with Google. Your datasets are private to this account.
        </div>
      </section>

      <section className="rounded-2xl border border-slate-800 bg-[#0D1422] p-5 md:p-7">
        <h2 className="font-semibold text-white">Session</h2>
        <p className="mt-2 text-sm text-slate-400">
          For your security, you are signed out automatically after a
          period of time.
        </p>

        <button
          onClick={logout}
          className="mt-5 flex items-center gap-2 rounded-xl border border-red-500/30 px-4 py-2.5 text-sm font-medium text-red-400 transition hover:bg-red-500/10"
        >
          <LogOut size={17} />
          Sign out
        </button>
      </section>

      <p className="text-center text-xs text-slate-600">
        InsightFlow AI · Version 1.0
      </p>
    </div>
  );
}

export default SettingsPage;