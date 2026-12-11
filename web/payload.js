/* Pure browser-form confirmation payload builder; also importable from Node tests. */
(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  if (root) root.WorkRightPayload = api;
})(typeof globalThis === "object" ? globalThis : this, function () {
  const numericFields = [
    "total_monthly_wage", "basic_wage", "housing_allowance", "other_allowances",
    "probation_months", "notice_period_days", "notice_days_employer",
    "notice_days_worker", "annual_leave_days", "weekly_rest_days", "term_months",
    "working_hours_per_day", "working_hours_per_week",
  ];
  const valueFields = new Set([...numericFields, "transport_allowance"]);
  const answerFields = new Set([
    "paid_recruitment_fee", "employer_holds_documents", "received_copy",
  ]);

  function nullableNumber(value) {
    if (value === null || value === undefined) return null;
    const text = String(value).trim();
    if (!text) return null;
    const number = Number(text);
    return Number.isFinite(number) ? number : text;
  }

  function buildConfirmPayload(sessionId, formEntries) {
    const entries = new Map();
    for (const [key, value] of formEntries) entries.set(String(key), String(value));

    const values = {};
    for (const field of numericFields) {
      values[field] = nullableNumber(entries.get(field));
    }

    const transport = entries.get("transport_allowance");
    if (transport === "employer_provided") {
      values.transport_allowance = transport;
    } else if (transport === "amount") {
      values.transport_allowance = nullableNumber(entries.get("transport_allowance_amount"));
    } else if (transport !== undefined) {
      values.transport_allowance = nullableNumber(transport);
    } else {
      values.transport_allowance = nullableNumber(entries.get("transport_allowance_amount"));
    }

    const answers = {};
    for (const field of answerFields) {
      if (entries.has(field)) answers[field] = entries.get(field);
    }

    // Keep the outgoing value object on the strict schema allowlist.
    for (const field of Object.keys(values)) {
      if (!valueFields.has(field)) delete values[field];
    }
    return { session_id: sessionId, values, answers };
  }

  return { buildConfirmPayload };
});
