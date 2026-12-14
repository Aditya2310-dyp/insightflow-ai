
import { useState,useEffect } from "react";
import DatasetsPage from "./components/datasets/DatasetsPage";
import AIAnalystPage from "./components/ai-analyst/AIAnalystPage";

import { getDatasets, getDatasetProfile } from "./lib/datasets";
import { getConversations } from "./lib/conversations";
import type { Dataset } from "./components/datasets/types";
import type { Conversation } from "./lib/conversations";

import {
  LayoutDashboard,
  Database,
  MessageSquareText,
  ChartNoAxesCombined,
  FileText,
  Settings,
  Search,
  Bell,
  Plus,
  ArrowUpRight,
  Upload,
  Activity,
  Rows3,
  Clock3,
  Menu,
  X,
  Sparkles,
} from "lucide-react";

import ProfileMenu from "./components/auth/ProfileMenu";
import VisualizationsPage from "./components/visualizations/VisualizationsPage";
import { useAuth } from "./components/auth/AuthGate";
import { getSavedVisualizations } from "./lib/visualizations";
import ReportsPage from "./components/reports/ReportsPage";

const navigation = [
  { name: "Dashboard", icon: LayoutDashboard },
  { name: "Datasets", icon: Database },
  { name: "AI Analyst", icon: MessageSquareText },
  { name: "Visualizations", icon: ChartNoAxesCombined },
  { name: "Reports", icon: FileText },
];

function App() {
  const [activePage, setActivePage] = useState("Dashboard");
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const {user} = useAuth();
  const [dashboardLoading, setDashboardLoading] = useState(true);
  const [dashboardError, setDashboardError] = useState("");
  const [dashboardWarning, setDashboardWarning] = useState("");

  const [dashboardData, setDashboardData] = useState({
    totalDatasets: 0,
    totalRows: 0,
    totalConversations: 0,
    totalVisualizations: 0,
    datasets: [] as Dataset[],
    conversations: [] as Conversation[],
  });

  
useEffect(() => {
  if (activePage !== "Dashboard") return;

  let cancelled = false;

  async function loadDashboard() {
    try {
      setDashboardLoading(true);
      setDashboardError("");
      setDashboardWarning("");

      const visualizationPromise = getSavedVisualizations()
        .then((response) => ({
          ...response,
          failed: false,
        }))
        .catch(() => ({
          total: 0,
          visualizations: [],
          failed: true,
        }));

      const [
        datasetResponse,
        conversationResponse,
        visualizationResponse,
      ] = await Promise.all([
        getDatasets(),
        getConversations(),
        visualizationPromise,
      ]);

      // Load dataset profiles independently.
      const profileResults = await Promise.allSettled(
        datasetResponse.datasets.map((dataset) =>
          getDatasetProfile(dataset.id)
        )
      );

      const successfulProfiles = profileResults
        .filter(
          (
            result
          ): result is PromiseFulfilledResult<
            Awaited<ReturnType<typeof getDatasetProfile>>
          > => result.status === "fulfilled"
        )
        .map((result) => result.value);

      const failedProfiles = profileResults.filter(
        (result) => result.status === "rejected"
      ).length;

      const totalRows = successfulProfiles.reduce(
        (total, profile) => total + profile.total_rows,
        0
      );

      if (!cancelled) {
        setDashboardData({
          totalDatasets: datasetResponse.total,
          totalRows,
          totalConversations: conversationResponse.total,
          totalVisualizations:
            visualizationResponse.total,
          datasets: datasetResponse.datasets,
          conversations: conversationResponse.conversations,
        });

        const warnings: string[] = [];

        if (failedProfiles > 0) {
          warnings.push(
            `Could not calculate row counts for ${failedProfiles} dataset(s).`
          );
        }

        if (visualizationResponse.failed) {
          warnings.push("Could not load saved visualizations.");
        }

        setDashboardWarning(warnings.join(" "));
      }
    } catch (error) {
      if (!cancelled) {
        setDashboardError(
          error instanceof Error
            ? error.message
            : "Failed to load dashboard data."
        );
      }
    } finally {
      if (!cancelled) {
        setDashboardLoading(false);
      }
    }
  }

  loadDashboard();

  return () => {
    cancelled = true;
  };
}, [activePage]);


  return (
    <div className="min-h-screen bg-[#080D18] text-slate-100">

      {/* Mobile overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/60 md:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-50 flex w-64 flex-col border-r border-slate-800 bg-[#0D1422] transition-transform duration-300 md:translate-x-0 ${
          sidebarOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        {/* Logo */}
        <div className="flex h-20 items-center justify-between border-b border-slate-800 px-6">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-600">
              <Activity size={22} className="text-white" />
            </div>

            <div>
              <h1 className="text-lg font-bold tracking-tight">
                InsightFlow<span className="text-blue-500">.</span>
              </h1>
              <p className="text-xs text-slate-500">
                AI Analytics Platform
              </p>
            </div>
          </div>

          <button
            className="text-slate-400 md:hidden"
            onClick={() => setSidebarOpen(false)}
          >
            <X size={20} />
          </button>
        </div>

        {/* Workspace navigation */}
        <div className="px-5 pt-7">
          <p className="mb-3 text-xs font-semibold uppercase tracking-widest text-slate-500">
            Workspace
          </p>

          <nav className="space-y-1">
            {navigation.map((item) => {
              const Icon = item.icon;
              const active = activePage === item.name;

              return (
                <button
                  key={item.name}
                  onClick={() => {
                    setActivePage(item.name);
                    setSidebarOpen(false);
                  }}
                  className={`flex w-full items-center gap-3 rounded-lg px-3 py-3 text-sm transition ${
                    active
                      ? "bg-blue-600/15 font-medium text-blue-400"
                      : "text-slate-400 hover:bg-slate-800/70 hover:text-white"
                  }`}
                >
                  <Icon size={19} />
                  {item.name}
                </button>
              );
            })}
          </nav>
        </div>

        {/* Bottom navigation */}
        <div className="mt-auto border-t border-slate-800 p-5">
          <button
            onClick={() => setActivePage("Settings")}
            className={`flex w-full items-center gap-3 rounded-lg px-3 py-3 text-sm ${
              activePage === "Settings"
                ? "bg-blue-600/15 text-blue-400"
                : "text-slate-400 hover:bg-slate-800 hover:text-white"
            }`}
          >
            <Settings size={19} />
            Settings
          </button>

          <div className="mt-5 flex items-center gap-3 rounded-xl bg-slate-800/50 p-3">
            {user?.picture ? (
            <img
              src={user.picture}
              alt="Profile"
              className="h-9 w-9 rounded-full object-cover"
            />
            ) : (
          <div className="flex h-9 w-9 items-center justify-center rounded-full bg-blue-600 text-sm font-bold">
            {user?.name?.charAt(0).toUpperCase() || "U"}
          </div>
          )}
            <div className="min-w-0">
              <p className="truncate text-sm font-medium text-white">
              {user?.name || "My Workspace"}
              </p>
              <p className="truncate text-xs text-slate-500">
              {user?.email || "Google Account"}
              </p>
            </div>
          </div>
        </div>
      </aside>

      {/* Main content */}
      <main className="min-h-screen md:ml-64">

        {/* Topbar */}
        <header className="sticky top-0 z-30 flex h-20 items-center justify-between border-b border-slate-800 bg-[#080D18]/95 px-5 backdrop-blur-xl md:px-8">

          <div className="flex items-center gap-3">
            <button
              onClick={() => setSidebarOpen(true)}
              className="rounded-lg p-2 text-slate-400 hover:bg-slate-800 md:hidden"
            >
              <Menu size={22} />
            </button>

            <div>
              <p className="text-sm font-medium text-slate-400">
                Workspace / {activePage}
              </p>

              <h2 className="text-lg font-semibold text-white">
                {activePage}
              </h2>
            </div>
          </div>

          <div className="flex items-center gap-3">

            <div className="hidden items-center gap-2 rounded-lg border border-slate-800 bg-[#0D1422] px-3 py-2 sm:flex">
              <Search size={17} className="text-slate-500" />

              <input
                placeholder="Search anything..."
                className="w-36 bg-transparent text-sm text-white outline-none placeholder:text-slate-600 lg:w-52"
              />

              <span className="rounded border border-slate-700 px-1.5 py-0.5 text-xs text-slate-500">
                /
              </span>
            </div>

            <button className="relative rounded-lg border border-slate-800 p-2.5 text-slate-400 hover:bg-slate-800">
              <Bell size={19} />
              <span className="absolute right-2 top-2 h-2 w-2 rounded-full bg-blue-500" />
            </button>

            <ProfileMenu
            onSettings={() => setActivePage("Settings")}
            />
          </div>
        </header>

        {/* Page content */}
        {activePage === "Datasets" ? (
          <DatasetsPage />
        ) : activePage === "AI Analyst" ? (
          <AIAnalystPage/>
        ): activePage === "Visualizations" ?(
          <VisualizationsPage/>
        ): activePage === "Reports" ? (
          <ReportsPage/>
        ):(
          <div className="mx-auto max-w-[1500px] p-5 md:p-8">

            {/* Welcome section */}
            <section className="mb-8 flex flex-col justify-between gap-5 lg:flex-row lg:items-center">
              <div>
                <div className="mb-2 flex items-center gap-2">
                  <Sparkles size={17} className="text-blue-400" />

                  <span className="text-sm font-medium text-blue-400">
                    Your AI-powered workspace
                  </span>
                </div>

                <h1 className="text-2xl font-bold tracking-tight md:text-3xl">
                  Welcome back!
                </h1>

                <p className="mt-2 text-sm text-slate-400 md:text-base">
                  Explore your data, discover insights, and make smarter decisions.
                </p>
              </div>

              <button
                onClick={() => setActivePage("Datasets")}
                className="flex items-center justify-center gap-2 rounded-xl bg-blue-600 px-5 py-3 text-sm font-semibold text-white shadow-lg shadow-blue-600/20 transition hover:bg-blue-500"
              >
                <Plus size={19} />
                New Dataset
              </button>
            </section>

            {/* Statistics */}
            <section className="mb-8 grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">

              <StatCard
                title="Total Datasets"
                value={dashboardLoading ? "..." : String(dashboardData.totalDatasets)}
                description="Your uploaded datasets"
                icon={Database}
              />

              <StatCard
                title="Total Rows"
                value={dashboardLoading ? "..." : dashboardData.totalRows.toLocaleString()}
                description="Across all datasets"
                icon={Rows3}
              />

              <StatCard
                title="AI Conversations"
                value={dashboardLoading ? "..." : String(dashboardData.totalConversations)}
                description="Analytics conversations"
                icon={MessageSquareText}
              />

              <StatCard
                title="Visualizations"
                value={dashboardLoading ? "..." : String(dashboardData.totalVisualizations)}
                description="Charts created"
                icon={ChartNoAxesCombined}
              />

            </section>
            {dashboardWarning && (
              <p className="mb-6 text-sm text-amber-400">
                {dashboardWarning}
              </p>
            )}

            {/* Main grid */}
            <section className="grid grid-cols-1 gap-6 xl:grid-cols-3">

              {/* Recent datasets */}
              <div className="rounded-2xl border border-slate-800 bg-[#0D1422] p-5 xl:col-span-2">

                <div className="mb-6 flex items-center justify-between">
                  <div>
                    <h3 className="text-base font-semibold">
                      Recent Datasets
                    </h3>

                    <p className="mt-1 text-sm text-slate-500">
                      Your recently uploaded data
                    </p>
                  </div>

                  <button
                    onClick={() => setActivePage("Datasets")}
                    className="flex items-center gap-1 text-sm font-medium text-blue-400 hover:text-blue-300"
                  >
                    View all <ArrowUpRight size={16} />
                  </button>
                </div>

                {dashboardError ? (
  <p className="py-10 text-center text-sm text-red-400">
    {dashboardError}
  </p>
) : dashboardLoading ? (
  <p className="py-10 text-center text-sm text-slate-400">
    Loading datasets...
  </p>
) : dashboardData.datasets.length === 0 ? (
  <div className="flex min-h-64 flex-col items-center justify-center text-center">
    <Database size={30} className="mb-4 text-slate-500" />
    <h4 className="font-semibold text-slate-200">
      No datasets yet
    </h4>
    <p className="mt-2 text-sm text-slate-500">
      Upload your first dataset to get started.
    </p>
    <button
      onClick={() => setActivePage("Datasets")}
      className="mt-5 rounded-lg border border-slate-700 px-4 py-2 text-sm hover:border-blue-500"
    >
      Upload Dataset
    </button>
  </div>
) : (
  <div className="space-y-3">
    {dashboardData.datasets.slice(0, 5).map((dataset) => (
      <div
        key={dataset.id}
        className="flex items-center justify-between rounded-xl border border-slate-800 p-4"
      >
        <div className="flex min-w-0 items-center gap-3">
          <div className="rounded-lg bg-blue-500/10 p-2">
            <Database size={19} className="text-blue-400" />
          </div>
          <div className="min-w-0">
            <p className="truncate text-sm font-medium text-white">
              {dataset.name}
            </p>
            <p className="truncate text-xs text-slate-500">
              {dataset.description || "Uploaded dataset"}
            </p>
          </div>
        </div>
        <span className="ml-3 text-xs text-emerald-400">
          Available
        </span>
      </div>
    ))}
  </div>
)}
              </div>

              {/* Quick actions */}
              <div className="rounded-2xl border border-slate-800 bg-[#0D1422] p-5">

                <h3 className="font-semibold">
                  Quick Actions
                </h3>

                <p className="mb-5 mt-1 text-sm text-slate-500">
                  Get started with your data
                </p>

                <div className="space-y-3">

                  <QuickAction
                    icon={Upload}
                    title="Upload Dataset"
                    description="Import CSV or Excel files"
                    onClick={() => setActivePage("Datasets")}
                  />

                  <QuickAction
                    icon={Sparkles}
                    title="Ask AI Analyst"
                    description="Ask questions in plain English"
                    onClick={() => setActivePage("AI Analyst")}
                  />

                  <QuickAction
                    icon={ChartNoAxesCombined}
                    title="Create Visualization"
                    description="Build charts from your data"
                    onClick={() => setActivePage("Visualizations")}
                  />

                  <QuickAction
                    icon={FileText}
                    title="Generate Report"
                    description="Explore your analytics reports"
                    onClick={() => setActivePage("Reports")}
                  />

                </div>
              </div>
            </section>

            {/* Activity */}
            <section className="mt-6 rounded-2xl border border-slate-800 bg-[#0D1422] p-5">

              <div className="mb-5 flex items-center gap-2">
                <Clock3 size={19} className="text-slate-400" />
                <h3 className="font-semibold">
                  Recent Activity
                </h3>
              </div>

              {dashboardError ? (
  <p className="py-5 text-center text-sm text-red-400">
    {dashboardError}
  </p>
) : dashboardLoading ? (
  <p className="py-5 text-center text-sm text-slate-400">
    Loading activity...
  </p>
) : dashboardData.conversations.length === 0 ? (
  <p className="py-5 text-center text-sm text-slate-500">
    Your recent AI conversations will appear here.
  </p>
) : (
  <div className="space-y-3">
    {[...dashboardData.conversations]
      .sort(
        (a, b) =>
          new Date(b.updated_at || b.created_at || 0).getTime() -
          new Date(a.updated_at || a.created_at || 0).getTime()
      )
      .slice(0, 5)
      .map((conversation) => (
        <div
          key={conversation.conversation_id}
          className="flex items-center gap-3 rounded-xl border border-slate-800 p-3"
        >
          <div className="rounded-lg bg-blue-500/10 p-2">
            <MessageSquareText
              size={18}
              className="text-blue-400"
            />
          </div>

          <div className="min-w-0 flex-1">
            <p className="truncate text-sm font-medium text-slate-200">
              {conversation.messages?.find(
                (message) => message.role === "user"
              )?.content || "AI Conversation"}
            </p>
            <p className="mt-1 text-xs text-slate-500">
              {conversation.dataset_name}
            </p>
          </div>

          <span className="shrink-0 text-xs text-slate-500">
            {conversation.updated_at || conversation.created_at
              ? new Date(
                  conversation.updated_at || conversation.created_at!
                ).toLocaleDateString()
              : "Recent"}
          </span>
        </div>
      ))}
  </div>
)}
            </section>

            <footer className="mt-8 pb-4 text-center text-xs text-slate-600">
              InsightFlow AI · Intelligent Data Analytics
            </footer>

          </div>
        )}

      </main>
    </div>
  );
}

function StatCard({
  title,
  value,
  description,
  icon: Icon,
}: {
  title: string;
  value: string;
  description: string;
  icon: React.ElementType;
}) {
  return (
    <div className="rounded-2xl border border-slate-800 bg-[#0D1422] p-5 transition hover:border-slate-700">
      <div className="flex items-center justify-between">
        <p className="text-sm text-slate-400">{title}</p>

        <div className="rounded-xl bg-blue-500/10 p-2.5">
          <Icon size={20} className="text-blue-400" />
        </div>
      </div>

      <h3 className="mt-5 text-3xl font-bold tracking-tight">
        {value}
      </h3>

      <p className="mt-1 text-xs text-slate-500">
        {description}
      </p>
    </div>
  );
}

function QuickAction({
  icon: Icon,
  title,
  description,
  onClick,
}: {
  icon: React.ElementType;
  title: string;
  description: string;
  onClick: () => void;
}) {
  return (
    <button
      onClick={onClick}
      className="flex w-full items-center gap-3 rounded-xl border border-slate-800 p-3 text-left transition hover:border-blue-500/50 hover:bg-slate-800/40"
    >
      <div className="rounded-lg bg-slate-800 p-2.5">
        <Icon size={19} className="text-blue-400" />
      </div>

      <div className="min-w-0 flex-1">
        <p className="text-sm font-medium text-slate-200">
          {title}
        </p>

        <p className="mt-1 text-xs text-slate-500">
          {description}
        </p>
      </div>

      <ArrowUpRight size={16} className="text-slate-600" />
    </button>
  );
}

export default App;
