"use strict";

// A made-up school for one question (24 December 2026): can a browser with no window, signed in to a course site only, get to
// the course's lecture recordings by opening the recordings line of the course's own menu? A made-up Canvas and a made-up
// Panopto, over https on this computer, with a certificate trusted by the throwaway browser alone (its key). The way from one
// to the other is the one the two real sites' standard describes (LTI 1.3): the menu line's page sends a form to the
// recordings site, which sends the browser back to the course site to be told who is asking, and gets a signed form in return.
// Nothing here is real, and how the real sites answer is not shown by it.
//
//   node evals/school/lectures/school.js      # prints one line of JSON, then answers until its input ends

const https = require("https");
const crypto = require("crypto");

const NAMES = { canvas: "canvas.made-up-school.test", panopto: "made-up-school.hosted.panopto.test" };
const CANVAS = "https://" + NAMES.canvas, PANOPTO = "https://" + NAMES.panopto;
const FOLDER = "0a1b2c3d-0000-4000-8000-00000000f001", L9 = "0a1b2c3d-0000-4000-8000-000000000009", L8 = "0a1b2c3d-0000-4000-8000-000000000008";

function der(tag, ...parts) { const body = Buffer.concat(parts), n = body.length; const head = n < 128 ? [n] : n < 256 ? [0x81, n] : [0x82, n >> 8, n & 255]; return Buffer.concat([Buffer.from([tag, ...head]), body]); }
const seq = (...parts) => der(0x30, ...parts);
function oid(dotted) { const n = dotted.split(".").map(Number), bytes = [n[0] * 40 + n[1]]; for (let v of n.slice(2)) { const part = [v & 0x7f]; while ((v = Math.floor(v / 128))) part.unshift((v & 0x7f) | 0x80); bytes.push(...part); } return der(0x06, Buffer.from(bytes)); }
const whole = (bytes) => der(0x02, bytes[0] & 0x80 ? Buffer.concat([Buffer.from([0]), bytes]) : bytes);
const when = (date) => der(0x17, Buffer.from(date.toISOString().replace(/[-:T]/g, "").slice(2, 14) + "Z"));
function certificate(names) {
  const { publicKey, privateKey } = crypto.generateKeyPairSync("ec", { namedCurve: "prime256v1" });
  const spki = publicKey.export({ type: "spki", format: "der" }), signedWith = seq(oid("1.2.840.10045.4.3.2"));
  const name = seq(der(0x31, seq(oid("2.5.4.3"), der(0x0c, Buffer.from("noir check play")))));
  const serial = crypto.randomBytes(8); serial[0] = (serial[0] & 0x7f) | 0x01;
  const body = seq(der(0xa0, whole(Buffer.from([2]))), whole(serial), signedWith, name, seq(when(new Date(Date.now() - 3600e3)), when(new Date(Date.now() + 48 * 3600e3))), name, spki,
    der(0xa3, seq(seq(oid("2.5.29.17"), der(0x04, seq(...names.map((one) => der(0x82, Buffer.from(one)))))))));
  const cert = seq(body, signedWith, der(0x03, Buffer.from([0]), crypto.sign("sha256", body, privateKey)));
  return { key: privateKey.export({ type: "pkcs8", format: "pem" }), cert: "-----BEGIN CERTIFICATE-----\n" + cert.toString("base64").replace(/(.{64})/g, "$1\n").trim() + "\n-----END CERTIFICATE-----\n", pin: crypto.createHash("sha256").update(spki).digest("base64") };
}

const page = (body) => `<!doctype html><html><head><link rel="icon" href="data:,"></head><body>${body}</body></html>`;
const form = (to, fields) => `<form id="go" method="post" action="${to}">${Object.entries(fields).map(([k, v]) => `<input type="hidden" name="${k}" value="${v}">`).join("")}</form><script>document.getElementById("go").submit()</script>`;
const asked = [];
const made = certificate(Object.values(NAMES));
const server = https.createServer({ key: made.key, cert: made.cert }, (req, res) => {
  const at = new URL(req.url, "https://x"), p = at.pathname, host = String(req.headers.host || "").split(":")[0], jar = String(req.headers.cookie || "");
  const send = (status, type, body, more) => { res.writeHead(status, Object.assign({ "Content-Type": type, "Cache-Control": "no-store" }, more || {})); res.end(body); };
  const html = (body, more) => send(200, "text/html; charset=utf-8", page(body), more), to = (where, more) => send(302, "text/plain", "", Object.assign({ Location: where }, more || {}));
  const json = (status, body) => send(status, "application/json; charset=utf-8", JSON.stringify(body));
  let sent = "";
  req.on("data", (piece) => { sent += piece; });
  req.on("end", () => {
    if (p === "/__asked") return json(200, asked);
    if (p === "/__forget") { asked.length = 0; return json(200, []); }
    const site = host === NAMES.canvas ? "canvas" : host === NAMES.panopto ? "panopto" : "?";
    const signed = site === "canvas" ? jar.includes("canvas_session=") : jar.includes(".ASPXAUTH=");
    asked.push({ site, method: req.method, path: p, signed, dest: req.headers["sec-fetch-dest"] || "" });
    if (site === "canvas") {
      if (p === "/__sign_in") return html("Signed in", { "Set-Cookie": "canvas_session=1; Path=/; Secure; HttpOnly; SameSite=None" });
      if (!signed) return p.startsWith("/api/v1/") ? json(401, { status: "unauthenticated" }) : p === "/login" ? html("Sign in here") : to("/login");
      if (p === "/api/v1/users/self") return json(200, { id: "77" });
      if (p === "/courses/1/external_tools/594") {
        const launch = form(`${PANOPTO}/Panopto/oidc/login`, { iss: "https://canvas.instructure.com", login_hint: "77", target_link_uri: `${PANOPTO}/Panopto/LTI/LTI.aspx`, client_id: "1" });
        // As the course site draws it: whole when asked for with no frame of its own around it, else in a frame inside its page.
        return at.searchParams.get("display") === "borderless" ? html(launch) : html(`The course's page<iframe name="tool_content" srcdoc='${launch.replace(/'/g, "&#39;")}'></iframe>`);
      }
      if (p === "/api/lti/authorize_redirect") return html(form(at.searchParams.get("redirect_uri"), { id_token: "signed-by-the-school", state: at.searchParams.get("state") }));
      return send(404, "text/html", page("no"));
    }
    if (site === "panopto") {
      if (p === "/Panopto/oidc/login") return to(`${CANVAS}/api/lti/authorize_redirect?redirect_uri=${encodeURIComponent(PANOPTO + "/Panopto/LTI/LTI.aspx")}&state=s1`, { "Set-Cookie": "lti_state=s1; Path=/; Secure; HttpOnly; SameSite=None" });
      if (p === "/Panopto/LTI/LTI.aspx") return new URLSearchParams(sent).get("id_token") === "signed-by-the-school" && jar.includes("lti_state=s1")
        ? to(`/Panopto/Pages/Sessions/List.aspx?embedded=1#folderID=%22${FOLDER}%22`, { "Set-Cookie": ".ASPXAUTH=made-up; Path=/; Secure; HttpOnly; SameSite=None" }) : send(403, "text/html", page("no"));
      if (p === "/Panopto/Pages/Sessions/List.aspx") return html(signed ? "The course's recordings" : "Sign in");
      if (p === "/Panopto/Services/Data.svc/GetSessions") {
        if (req.method !== "POST" || !String(req.headers["content-type"] || "").startsWith("application/json")) return json(400, {});
        if (!signed) return json(200, { d: { Results: [], TotalNumber: 0 } });
        return json(200, { d: { TotalNumber: 2, Results: [{ DeliveryID: L9, SessionName: "Lecture 9: Water supply networks", FolderID: FOLDER, FolderName: "CIVE 310", Duration: 3000, StartTime: "/Date(1766000000000)/" },
          { DeliveryID: L8, SessionName: "Lecture 8: Pumps", FolderID: FOLDER, FolderName: "CIVE 310", Duration: 2900, StartTime: "/Date(1765800000000)/" }] } });
      }
      if (p === "/Panopto/Pages/Transcription/GenerateSRT.ashx") return signed ? send(200, "text/plain; charset=utf-8", "1\r\n00:00:00,000 --> 00:00:04,000\r\nGood morning. A made-up lecture.\r\n") : to("/Panopto/Pages/Auth/Login.aspx");
      if (p === "/Panopto/Pages/Auth/Login.aspx") return html("Sign in");
    }
    return send(404, "text/html", page("no"));
  });
});
server.listen(0, "127.0.0.1", () => process.stdout.write(JSON.stringify({ port: server.address().port, names: NAMES, canvas: CANVAS, panopto: PANOPTO, folder: FOLDER, lecture: L9, pin: made.pin }) + "\n"));
process.stdin.on("end", () => process.exit(0));
process.stdin.resume();
