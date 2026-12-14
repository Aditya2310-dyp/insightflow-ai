
import { useEffect, useRef, useState } from "react";
import {
  UserRound,
  Settings,
  ShieldCheck,
  LogOut,
  ChevronDown,
} from "lucide-react";

import { useAuth } from "./AuthGate";

type ProfileMenuProps = {
  onSettings: () => void;
};

function ProfileMenu({ onSettings }: ProfileMenuProps) {
  const { user, logout } = useAuth();

  const [open, setOpen] = useState(false);
  const [showProfile, setShowProfile] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    function handleOutsideClick(event: MouseEvent) {
      if (
        menuRef.current &&
        !menuRef.current.contains(event.target as Node)
      ) {
        setOpen(false);
        setShowProfile(false);
      }
    }

    document.addEventListener("mousedown", handleOutsideClick);

    return () => {
      document.removeEventListener("mousedown", handleOutsideClick);
    };
  }, []);

  const initials = user?.name
    ? user.name
        .split(" ")
        .map((part) => part[0])
        .join("")
        .slice(0, 2)
        .toUpperCase()
    : "U";

  return (
    <div className="relative" ref={menuRef}>
      <button
        onClick={() => {
          setOpen(!open);
          setShowProfile(false);
        }}
        className="flex items-center gap-2 rounded-xl border border-slate-800 bg-[#0D1422] p-1.5 pr-3 transition hover:border-slate-600"
        aria-label="Open account menu"
        aria-expanded={open}
      >
        {user?.picture ? (
          <img
            src={user.picture}
            alt="Profile"
            className="h-9 w-9 rounded-full object-cover"
          />
        ) : (
          <div className="flex h-9 w-9 items-center justify-center rounded-full bg-blue-600 text-sm font-semibold text-white">
            {initials}
          </div>
        )}

        <ChevronDown size={15} className="text-slate-400" />
      </button>

      {open && (
        <div className="absolute right-0 top-14 z-50 w-72 overflow-hidden rounded-xl border border-slate-700 bg-[#111B2D] shadow-2xl">
          <div className="border-b border-slate-800 p-4">
            <div className="flex items-center gap-3">
              {user?.picture ? (
                <img
                  src={user.picture}
                  alt="Profile"
                  className="h-11 w-11 rounded-full object-cover"
                />
              ) : (
                <div className="flex h-11 w-11 items-center justify-center rounded-full bg-blue-600 font-semibold">
                  {initials}
                </div>
              )}

              <div className="min-w-0">
                <p className="truncate text-sm font-semibold text-white">
                  {user?.name || "InsightFlow User"}
                </p>
                <p className="truncate text-xs text-slate-400">
                  {user?.email || "Signed in"}
                </p>
              </div>
            </div>
          </div>

          <div className="p-2">
            <button
              onClick={() => setShowProfile(!showProfile)}
              className="flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-left text-sm text-slate-300 hover:bg-slate-800"
            >
              <UserRound size={17} />
              Account details
            </button>

            {showProfile && (
              <div className="mx-2 mb-2 rounded-lg border border-slate-700 bg-[#0B1321] p-3">
                <p className="text-xs text-slate-500">Full name</p>
                <p className="mb-3 text-sm text-slate-200">
                  {user?.name || "Not available"}
                </p>

                <p className="text-xs text-slate-500">Email address</p>
                <p className="break-all text-sm text-slate-200">
                  {user?.email || "Not available"}
                </p>
              </div>
            )}

            <button
              onClick={() => {
                setOpen(false);
                onSettings();
              }}
              className="flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-left text-sm text-slate-300 hover:bg-slate-800"
            >
              <Settings size={17} />
              Settings
            </button>

            <div className="mx-3 my-2 border-t border-slate-800" />

            <div className="flex items-center gap-3 px-3 py-2 text-xs text-slate-500">
              <ShieldCheck size={16} className="text-green-400" />
              Signed in securely with Google
            </div>

            <button
              onClick={logout}
              className="flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-left text-sm font-medium text-red-400 hover:bg-red-500/10"
            >
              <LogOut size={17} />
              Logout
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

export default ProfileMenu;
