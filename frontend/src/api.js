// Every call to the FastAPI server lives here, so the pages never build URLs themselves.

async function errorText(res) {
  try {
    const body = await res.json();
    if (typeof body.detail === "string") return body.detail;
    if (Array.isArray(body.detail)) {
      return body.detail.map((d) => `${(d.loc || []).slice(1).join(".")}: ${d.msg}`).join("; ");
    }
  } catch {
    // the body was not JSON: fall through
  }
  return `${res.status} ${res.statusText}`;
}

async function request(path, options = {}) {
  const res = await fetch(`/api${path}`, options);
  if (!res.ok) throw new Error(await errorText(res));
  return res.status === 204 ? null : res.json();
}

const withJson = (method, body) => ({
  method,
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

export const fileUrl = (id, kind, download = false) =>
  `/api/jobs/${id}/files/${kind}${download ? "?download=true" : ""}`;

export const api = {
  languages: () => request("/languages"),
  listJobs: () => request("/jobs"),
  getJob: (id) => request(`/jobs/${id}`),
  createJob: (formData) => request("/jobs", { method: "POST", body: formData }),
  deleteJob: (id) => request(`/jobs/${id}`, { method: "DELETE" }),
  renderJob: (id) => request(`/jobs/${id}/render`, { method: "POST" }),
  styles: () => request("/styles"),
  getProject: (id) => request(`/jobs/${id}/project`),
  saveProject: (id, project) => request(`/jobs/${id}/project`, withJson("PUT", project)),
  getSettings: () => request("/settings"),
  saveSettings: (settings) => request("/settings", withJson("PUT", settings)),
  deleteKey: () => request("/settings/key", { method: "DELETE" }),

  // returns the PNG as a Blob (not JSON), so it has its own error handling
  async preview(id, body) {
    const res = await fetch(`/api/jobs/${id}/preview`, withJson("POST", body));
    if (!res.ok) throw new Error(await errorText(res));
    return res.blob();
  },
};