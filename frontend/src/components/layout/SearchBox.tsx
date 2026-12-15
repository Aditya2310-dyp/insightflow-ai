import { useEffect, useMemo, useRef, useState } from "react";
import { Database, Search } from "lucide-react";
import type { LucideIcon } from "lucide-react";

import { getDatasets } from "../../lib/datasets";
import type { Dataset } from "../datasets/types";

type Page = { name: string; icon: LucideIcon };

type SearchBoxProps = {
  pages: Page[];
  onNavigate: (page: string) => void;
};

type Result = {
  key: string;
  label: string;
  hint: string;
  icon: LucideIcon;
  page: string;
};

function SearchBox({ pages, onNavigate }: SearchBoxProps) {
  const [query, setQuery] = useState("");
  const [open, setOpen] = useState(false);
  const [highlight, setHighlight] = useState(0);
  const [datasets, setDatasets] = useState<Dataset[]>([]);

  const inputRef = useRef<HTMLInputElement>(null);
  const boxRef = useRef<HTMLDivElement>(null);
  const loaded = useRef(false);

  // Load the user's datasets the first time the box is used.
  function loadDatasets() {
    if (loaded.current) return;
    loaded.current = true;

    getDatasets()
      .then((response) => setDatasets(response.datasets))
      .catch(() => {
        loaded.current = false;
      });
  }

  // Press "/" anywhere to start searching.
  useEffect(() => {
    function handleKey(event: KeyboardEvent) {
      const target = event.target as HTMLElement;
      const typing =
        target.tagName === "INPUT" ||
        target.tagName === "TEXTAREA" ||
        target.tagName === "SELECT" ||
        target.isContentEditable;

      if (event.key === "/" && !typing) {
        event.preventDefault();
        inputRef.current?.focus();
      }
    }

    document.addEventListener("keydown", handleKey);
    return () => document.removeEventListener("keydown", handleKey);
  }, []);

  // Close when clicking elsewhere.
  useEffect(() => {
    function handleClick(event: MouseEvent) {
      if (!boxRef.current?.contains(event.target as Node)) {
        setOpen(false);
      }
    }

    document.addEventListener("mousedown", handleClick);
    return () => document.removeEventListener("mousedown", handleClick);
  }, []);

  const results = useMemo<Result[]>(() => {
    const text = query.trim().toLowerCase();

    const pageResults = pages
      .filter((page) => page.name.toLowerCase().includes(text))
      .map((page) => ({
        key: `page-${page.name}`,
        label: page.name,
        hint: "Page",
        icon: page.icon,
        page: page.name,
      }));

    const datasetResults = text
      ? datasets
          .filter((dataset) => dataset.name.toLowerCase().includes(text))
          .slice(0, 6)
          .map((dataset) => ({
            key: `dataset-${dataset.id}`,
            label: dataset.name,
            hint: "Dataset",
            icon: Database,
            page: "Datasets",
          }))
      : [];

    return [...pageResults, ...datasetResults];
  }, [query, pages, datasets]);

  function choose(result: Result) {
    onNavigate(result.page);
    setQuery("");
    setOpen(false);
    (document.activeElement as HTMLElement | null)?.blur();
  }

  function handleKeyDown(event: React.KeyboardEvent<HTMLInputElement>) {
    if (event.key === "Escape") {
      setOpen(false);
      event.currentTarget.blur();
    } else if (event.key === "ArrowDown") {
      event.preventDefault();
      setHighlight((value) => Math.min(value + 1, results.length - 1));
    } else if (event.key === "ArrowUp") {
      event.preventDefault();
      setHighlight((value) => Math.max(value - 1, 0));
    } else if (event.key === "Enter" && results[highlight]) {
      choose(results[highlight]);
    }
  }

  return (
    <div className="relative hidden sm:block" ref={boxRef}>
      <div className="flex items-center gap-2 rounded-lg border border-slate-800 bg-[#0D1422] px-3 py-2 focus-within:border-blue-500">
        <Search size={17} className="text-slate-500" />

        <input
          ref={inputRef}
          value={query}
          onChange={(event) => {
            setQuery(event.target.value);
            setHighlight(0);
            setOpen(true);
          }}
          onFocus={() => {
            loadDatasets();
            setOpen(true);
          }}
          onKeyDown={handleKeyDown}
          placeholder="Search pages and datasets"
          aria-label="Search pages and datasets"
          className="w-36 bg-transparent text-sm text-white outline-none placeholder:text-slate-600 lg:w-56"
        />

        <span className="rounded border border-slate-700 px-1.5 py-0.5 text-xs text-slate-500">
          /
        </span>
      </div>

      {open && (
        <div className="absolute right-0 top-12 z-50 w-72 overflow-hidden rounded-xl border border-slate-700 bg-[#111B2D] p-1.5 shadow-2xl">
          {results.length === 0 ? (
            <p className="px-3 py-3 text-sm text-slate-500">
              No results for "{query}"
            </p>
          ) : (
            results.map((result, index) => {
              const Icon = result.icon;

              return (
                <button
                  key={result.key}
                  onMouseEnter={() => setHighlight(index)}
                  onClick={() => choose(result)}
                  className={`flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-left text-sm ${
                    index === highlight
                      ? "bg-slate-800 text-white"
                      : "text-slate-300"
                  }`}
                >
                  <Icon size={16} className="shrink-0 text-slate-400" />
                  <span className="min-w-0 flex-1 truncate">
                    {result.label}
                  </span>
                  <span className="text-xs text-slate-500">
                    {result.hint}
                  </span>
                </button>
              );
            })
          )}
        </div>
      )}
    </div>
  );
}

export default SearchBox;