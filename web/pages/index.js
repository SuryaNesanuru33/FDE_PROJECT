import { useEffect, useState } from "react";
import Head from "next/head";

async function api(path, body) {
  const response = await fetch(
    "/api/" + path,
    body
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        }
      : {},
  );
  if (!response.ok)
    throw Error(
      response.status === 409
        ? "Ticket changed. Refresh the queue."
        : "Service unavailable. Retry shortly.",
    );
  return response.json();
}

function Dashboard({ stats: s, value }) {
  const saved = s.reviewed * s.minutes - s.seconds / 60;
  const cards = value
    ? [
        ["Tickets reviewed", s.reviewed],
        ["Accepted", s.accepted],
        ["Corrected", s.reviewed - s.accepted],
        ["Flagged for review", s.escalated],
        [
          "Average review",
          s.reviewed ? Math.round(s.seconds / s.reviewed) + " sec" : "—",
        ],
        ["Model spend", "$" + s.cost.toFixed(4)],
      ]
    : [
        ["Waiting", s.pending],
        ["Raw events", s.landed],
        ["Quarantined", s.quarantined],
        ["Model fallbacks", s.failures],
        ["Triage p95", s.p95.toFixed(2) + " ms"],
        ["Routing mode", s.mode],
      ];
  return (
    <section className="dash">
      <small>{value ? "VALUE REPORT" : "SYSTEM HEALTH"}</small>
      <h1>
        {value
          ? Math.abs(saved).toFixed(1) +
            " minutes " +
            (saved >= 0 ? "saved" : "over baseline") +
            " across " +
            s.reviewed +
            " reviews"
          : s.run?.failure
            ? "Import failed"
            : s.run?.finished
              ? "Latest import complete"
              : "Import in progress"}
      </h1>
      <p>
        {value
          ? "Estimated against " +
            s.minutes +
            " minutes per ticket. Review time includes idle time."
          : "Last event received " +
            (s.latest ? new Date(s.latest).toLocaleString() : "—")}
      </p>
      <div className="cards">
        {cards.map(([name, n]) => (
          <article key={name}>
            {name}
            <h2>{n.toLocaleString()}</h2>
          </article>
        ))}
      </div>
      {value ? (
        <article>
          Acceptance rate{" "}
          <b>{s.reviewed ? Math.round((s.accepted / s.reviewed) * 100) : 0}%</b>
          <progress value={s.accepted} max={s.reviewed || 1} />
        </article>
      ) : (
        <article>
          Import #{s.run?.id} · {s.run?.landed} received · {s.run?.changed}{" "}
          changed · {s.run?.rejected} rejected ·{" "}
          {s.run?.failure || "No recorded failure"}
        </article>
      )}
    </section>
  );
}

export default function Home() {
  const [tab, T] = useState("Queue"),
    [q, Q] = useState({ items: [] }),
    [stats, S] = useState({}),
    [key, K] = useState(""),
    [data, D] = useState(null),
    [edit, E] = useState(null),
    [error, X] = useState(""),
    [busy, B] = useState(false);
  async function refresh(reset = false) {
    try {
      const [queue, stats] = await Promise.all([api("queue"), api("stats")]);
      S(stats);
      Q(queue);
      X("");
      K((k) => (reset || !k ? queue.items[0]?.id || "" : k));
    } catch (e) {
      X(e.message);
    }
  }
  useEffect(() => {
    refresh();
    const timer = setInterval(() => refresh(), 10000);
    return () => clearInterval(timer);
  }, []);
  useEffect(() => {
    let active = true;
    D(null);
    E(null);
    if (key)
      api("ticket/" + key)
        .then((x) => active && D(x))
        .catch((e) => active && X(e.message));
    return () => {
      active = false;
    };
  }, [key]);
  const t = data?.ticket,
    s = data?.run.suggestion;
  const fields = s && {
    category: s.category,
    urgency: s.urgency,
    draft: s.draft,
  };
  async function save() {
    if (!s || busy || key !== t.ticketId) return;
    B(true);
    try {
      await api("decision/" + data.run.id, {
        ...(edit || fields),
        accepted: !edit,
      });
      D(null);
      await refresh(true);
    } catch (e) {
      X(e.message);
    } finally {
      B(false);
    }
  }
  useEffect(() => {
    function handler(e) {
      if (tab !== "Queue" || busy || e.ctrlKey || e.metaKey || e.repeat) return;
      if (e.key === "Escape") E(null);
      if (edit || !s) return;
      const idx = q.items.findIndex((x) => x.id === key);
      if (e.key === "a") save();
      if (e.key === "c") E(fields);
      if (["j", "k"].includes(e.key))
        K(q.items[idx + (e.key === "j" ? 1 : -1)]?.id || key);
    }
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  });
  return (
    <>
      <Head>
        <title>TriageDesk · Agent workspace</title>
      </Head>
      <header>
        <strong>
          <i>≋</i> TriageDesk
        </strong>
        <nav>
          {["Queue", "Value", "Health"].map((x) => (
            <button
              key={x}
              className={tab === x ? "on" : ""}
              onClick={() => T(x)}
            >
              {x}
            </button>
          ))}
        </nav>
        <span>{q.name}</span>
        <b className="avatar">AR</b>
      </header>
      {error && (
        <button role="alert" onClick={() => refresh(true)}>
          {error} ↻
        </button>
      )}
      {tab !== "Queue" && stats.run ? (
        <Dashboard stats={stats} value={tab === "Value"} />
      ) : (
        <main>
          <aside>
            <div className="title">
              Inbox <em>{stats.pending?.toLocaleString()}</em>
              <button aria-label="Refresh" onClick={() => refresh(true)}>
                ↻
              </button>
            </div>
            {q.items.map((item) => (
              <button
                disabled={busy}
                key={item.id}
                className={"row " + (item.id === key ? "active" : "")}
                onClick={() => K(item.id)}
              >
                <b>{item.sender}</b>
                <small>{item.id}</small>
                <div>{item.subject}</div>
              </button>
            ))}
          </aside>
          {t ? (
            <>
              <section className="message">
                <small>INBOX　 /　 {key}</small>
                <h1>{t.subj}</h1>
                <div className="by">
                  <b className="avatar">
                    {t.sender
                      .split(" ")
                      .map((x) => x[0])
                      .join("")
                      .slice(0, 2)}
                  </b>
                  <div>
                    <b>{t.sender}</b>
                    <div>{t.fromAddr}</div>
                  </div>
                </div>
                <p>{t.bodyText}</p>
                <footer>
                  {data.account || "No linked account"} ·{" "}
                  {new Date(t.createdOn).toLocaleString()}
                </footer>
              </section>
              <section className="panel">
                <article>
                  <div className="title">
                    ✦　{edit ? "Correct routing" : "Suggestion"}{" "}
                    <em>{s.source}</em>
                  </div>
                  {s.escalate && (
                    <p className="warning">Manual review required</p>
                  )}
                  <div className="level">
                    Confidence <b>{Math.round(s.confidence * 100)}%</b>
                  </div>
                  <progress value={s.confidence} max="1" />
                  {["category", "urgency"].map((k) => (
                    <label key={k}>
                      {k}
                      {edit ? (
                        <select
                          autoFocus={k === "category"}
                          value={edit[k]}
                          onChange={(e) => E({ ...edit, [k]: e.target.value })}
                        >
                          {(k === "category"
                            ? Object.keys(q.teams)
                            : ["Normal", "High"]
                          ).map((x) => (
                            <option key={x}>{x}</option>
                          ))}
                        </select>
                      ) : (
                        <b>{s[k]}</b>
                      )}
                    </label>
                  ))}
                  <label>
                    Team <b>{q.teams[(edit || s).category]}</b>
                  </label>
                  <h4>Why this route?</h4>
                  <div>{s.why}</div>
                  <h4>Draft reply</h4>
                  {edit ? (
                    <textarea
                      aria-label="Draft reply"
                      value={edit.draft}
                      onChange={(e) => E({ ...edit, draft: e.target.value })}
                    />
                  ) : (
                    <p className="draft">{s.draft}</p>
                  )}
                  <div className="actions">
                    <button
                      disabled={busy}
                      onClick={() => E(edit ? null : fields)}
                    >
                      {edit ? "Cancel" : "Correct　C"}
                    </button>
                    <button className="primary" disabled={busy} onClick={save}>
                      {edit ? "Save correction" : "✓ Accept　A"}
                    </button>
                  </div>
                  <center>Internal review only · No email sent</center>
                </article>
                <center>J / K　Next / previous ticket</center>
              </section>
            </>
          ) : (
            <section className="message">
              {key ? "Loading ticket…" : "No pending tickets"}
            </section>
          )}
        </main>
      )}
    </>
  );
}
