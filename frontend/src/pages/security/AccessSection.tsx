/* Security: who can do what, and the account and storage basics. Each role has its own colour. */

const ROLES = [
  {
    role: "Analyst",
    tone: "teal",
    canDo: ["Upload tenders", "Track status", "Render reports"],
  },
  {
    role: "Reviewer",
    tone: "amber",
    canDo: ["Review flagged answers", "Approve or correct", "Release nothing unapproved"],
  },
  {
    role: "Admin",
    tone: "navy",
    canDo: ["Manage the question bank", "Manage users", "Read the audit trail"],
  },
];

const BASICS = [
  "Sign-in through Microsoft Entra",
  "Short-lived sessions",
  "Uploads and reports encrypted at rest",
  "Every action logged with who and when",
];

export function AccessSection() {
  return (
    <section className="sc-access" aria-labelledby="sc-access-title">
      <div className="container">
        <div className="sc-access__head" data-reveal>
          <span className="sc-eyebrow">Access and storage</span>
          <h2 id="sc-access-title" className="sc-h2">
            Who sees what.
          </h2>
        </div>
        <div className="sc-access__grid">
          <div className="sc-roles">
            {ROLES.map((item) => (
              <article key={item.role} className={`sc-role sc-role--${item.tone}`} data-reveal>
                <h3>{item.role}</h3>
                <ul>
                  {item.canDo.map((task) => (
                    <li key={task}>{task}</li>
                  ))}
                </ul>
              </article>
            ))}
          </div>
          <aside className="sc-basics" data-reveal aria-label="Account and storage basics">
            <h3>The basics, always on</h3>
            <ul>
              {BASICS.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </aside>
        </div>
      </div>
    </section>
  );
}
