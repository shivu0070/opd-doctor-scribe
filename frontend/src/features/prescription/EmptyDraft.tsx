import type { ReactNode } from "react";
import Icon from "../../shared/Icon";

type Props = { banners: ReactNode; title: string; detail: string; busy: boolean };

/** The two right-hand columns before there is a draft. */
export default function EmptyDraft({ banners, title, detail, busy }: Props) {
  return (
    <>
      <section className="col rx" id="draft">
        <div className="col-head">
          <h2><Icon name="pill" /> Prescription</h2>
          <p>Review and complete the prescription from your dictation.</p>
        </div>
        {banners}
        <div className={`empty ${busy ? "busy" : ""}`} role="status">
          <Icon name={busy ? "sparkle" : "pill"} />
          <strong>{title}</strong>
          {detail}
        </div>
      </section>
      <aside className="col notes">
        <div className="col-head">
          <h2><Icon name="notes" /> Visit notes</h2>
          <p>Complaints, vitals, diagnosis, tests and advice appear here.</p>
        </div>
      </aside>
      <footer className="actionbar">
        <div className="status">
          <strong>No prescription yet</strong>
        </div>
        <button type="button" className="primary" disabled>
          <Icon name="print" /> Approve &amp; print
        </button>
      </footer>
    </>
  );
}
