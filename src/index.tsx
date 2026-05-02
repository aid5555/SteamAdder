import {
  ButtonItem,
  PanelSection,
  PanelSectionRow,
  staticClasses,
} from "@decky/ui";
import { callable, definePlugin } from "@decky/api";
import { useState, useEffect, VFC } from "react";

interface DirEntry {
  name: string;
  path: string;
  is_dir: boolean;
}

interface DirResult {
  current: string;
  entries: DirEntry[];
}

interface Shortcut {
  id: string;
  name: string;
  exe: string;
}

const listDirectory = callable<[string], DirResult>("list_directory");
const addShortcut = callable<[string, string], { success: boolean; message: string }>("add_shortcut");
const listShortcuts = callable<[], { shortcuts: Shortcut[] }>("list_shortcuts");
const removeShortcut = callable<[string], { success: boolean }>("remove_shortcut");

const ADDABLE_EXTS = [".sh", ".exe", ".desktop"];
const canAdd = (name: string) => ADDABLE_EXTS.some(e => name.toLowerCase().endsWith(e));

const QUICK_PATHS = [
  { label: "Home", path: "/home/deck" },
  { label: "Downloads", path: "/home/deck/Downloads" },
  { label: "Desktop", path: "/home/deck/Desktop" },
  { label: "Games", path: "/home/deck/Games" },
  { label: "SD Card", path: "/run/media" },
];

const Content: VFC = () => {
  const [view, setView] = useState<"home" | "browse">("home");
  const [path, setPath] = useState("/home/deck");
  const [entries, setEntries] = useState<DirEntry[]>([]);
  const [shortcuts, setShortcuts] = useState<Shortcut[]>([]);
  const [status, setStatus] = useState("");
  const [busy, setBusy] = useState(false);
  const [pendingDelete, setPendingDelete] = useState<string | null>(null);

  const refreshShortcuts = async () => {
    const res = await listShortcuts();
    setShortcuts(res.shortcuts);
  };

  const loadDir = async (p: string) => {
    setBusy(true);
    const res = await listDirectory(p);
    setEntries(res.entries);
    setPath(res.current);
    setBusy(false);
  };

  useEffect(() => { refreshShortcuts(); }, []);

  useEffect(() => {
    if (view === "browse") loadDir(path);
  }, [view]);

  const handleAdd = async (entry: DirEntry) => {
    setBusy(true);
    const name = entry.name.replace(/\.[^.]+$/, "");
    const res = await addShortcut(name, entry.path);
    setStatus(res.message);
    if (res.success) await refreshShortcuts();
    setBusy(false);
  };

  const handleRemove = async (id: string) => {
    setPendingDelete(null);
    const res = await removeShortcut(id);
    if (res.success) {
      await refreshShortcuts();
      setStatus("Removed. Restart Steam to apply.");
    }
  };

  const goUp = () => {
    const parent = path.split("/").slice(0, -1).join("/") || "/";
    loadDir(parent);
  };

  if (view === "browse") {
    return (
      <>
        <PanelSection title="Browse Files">
          <PanelSectionRow>
            <div style={{ fontSize: "11px", color: "#aaa", wordBreak: "break-all" }}>
              {path}
            </div>
          </PanelSectionRow>
          <PanelSectionRow>
            <ButtonItem layout="below" onClick={() => setView("home")}>
              ← Back
            </ButtonItem>
          </PanelSectionRow>
          {path !== "/" && (
            <PanelSectionRow>
              <ButtonItem layout="below" onClick={goUp} disabled={busy}>
                ↑ Up one folder
              </ButtonItem>
            </PanelSectionRow>
          )}
        </PanelSection>

        <PanelSection title="Quick Locations">
          {QUICK_PATHS.map(q => (
            <PanelSectionRow key={q.path}>
              <ButtonItem layout="below" onClick={() => loadDir(q.path)} disabled={busy}>
                {q.label}
              </ButtonItem>
            </PanelSectionRow>
          ))}
        </PanelSection>

        <PanelSection title="Contents">
          {busy && <PanelSectionRow><div style={{ color: "#aaa" }}>Loading…</div></PanelSectionRow>}
          {!busy && entries.length === 0 && (
            <PanelSectionRow><div style={{ color: "#aaa" }}>Empty folder</div></PanelSectionRow>
          )}
          {entries.map(entry => (
            <PanelSectionRow key={entry.path}>
              <ButtonItem
                layout="below"
                onClick={() => entry.is_dir ? loadDir(entry.path) : handleAdd(entry)}
                disabled={busy || (!entry.is_dir && !canAdd(entry.name))}
              >
                {entry.is_dir ? "📁 " : canAdd(entry.name) ? "➕ " : "📄 "}
                {entry.name}
              </ButtonItem>
            </PanelSectionRow>
          ))}
        </PanelSection>
      </>
    );
  }

  return (
    <>
      <PanelSection title="My Shortcuts">
        {shortcuts.length === 0 && (
          <PanelSectionRow>
            <div style={{ color: "#aaa", fontSize: "13px" }}>No shortcuts added yet.</div>
          </PanelSectionRow>
        )}
        {shortcuts.map(s => (
          <PanelSectionRow key={s.id}>
            <ButtonItem
              layout="below"
              onClick={() => {
                if (pendingDelete === s.id) {
                  handleRemove(s.id);
                } else {
                  setPendingDelete(s.id);
                }
              }}
            >
              {pendingDelete === s.id
                ? `⚠ Confirm remove "${s.name}"?`
                : `🎮 ${s.name}`}
            </ButtonItem>
          </PanelSectionRow>
        ))}
        {pendingDelete && (
          <PanelSectionRow>
            <ButtonItem layout="below" onClick={() => setPendingDelete(null)}>
              Cancel
            </ButtonItem>
          </PanelSectionRow>
        )}
      </PanelSection>

      <PanelSection>
        <PanelSectionRow>
          <ButtonItem
            layout="below"
            onClick={() => { setStatus(""); setPendingDelete(null); setView("browse"); }}
          >
            + Browse &amp; Add Shortcut
          </ButtonItem>
        </PanelSectionRow>
        {status && (
          <PanelSectionRow>
            <div style={{ fontSize: "12px", color: "#aaa" }}>{status}</div>
          </PanelSectionRow>
        )}
      </PanelSection>
    </>
  );
};

export default definePlugin(() => ({
  name: "SteamAdder",
  titleView: <div className={staticClasses.Title}>SteamAdder</div>,
  content: <Content />,
  icon: <span style={{ fontWeight: "bold", fontSize: "14px" }}>+</span>,
  onDismount() {},
}));
