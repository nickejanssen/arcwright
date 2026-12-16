import type { ReactNode } from "react";

interface FolderProps {
  // The word on the folder's tab.
  tab: string;
  title?: string;
  tone?: "manila" | "plum";
  as?: "section" | "fieldset";
  children: ReactNode;
}

// A case-file folder: a tab, and a sheet of contents under it.
export default function Folder({
  tab,
  title,
  tone = "manila",
  as = "section",
  children,
}: FolderProps) {
  const body = (
    <div className="cf-folder-body">
      {title && <h3 className="cf-folder-title">{title}</h3>}
      {children}
    </div>
  );
  const name = `cf-folder cf-folder-${tone}`;
  if (as === "fieldset") {
    return (
      <fieldset className={name}>
        <legend className="cf-folder-tab">{tab}</legend>
        {body}
      </fieldset>
    );
  }
  return (
    <section className={name}>
      <div className="cf-folder-tab">{tab}</div>
      {body}
    </section>
  );
}
