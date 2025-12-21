import { FormEvent, useState } from "react";
import { useRouter } from "next/router";

import { hostedUiUrl, login } from "../lib/auth";
import { saveTokens } from "../lib/session";

export default function LoginPage() {
  const router = useRouter();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const tokens = await login(username, password);
      saveTokens(tokens);
      router.push("/dashboard");
    } catch (err: any) {
      setError(err?.message || "Login failed");
    } finally {
      setLoading(false);
    }
  }

  const googleUrl = hostedUiUrl("Google");
  const microsoftUrl = hostedUiUrl("Microsoft");

  return (
    <div style={styles.container}>
      <div style={styles.card}>
        <h1 style={{ marginBottom: 8 }}>InvoiceCodex</h1>
        <p style={{ marginTop: 0, color: "#94a3b8" }}>Autenticación</p>
        <form onSubmit={handleSubmit} style={styles.form}>
          <label style={styles.label}>
            Usuario
            <input
              style={styles.input}
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              required
            />
          </label>
          <label style={styles.label}>
            Contraseña
            <input
              type="password"
              style={styles.input}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
            />
          </label>
          {error && <div style={styles.error}>{error}</div>}
          <button type="submit" style={styles.button} disabled={loading}>
            {loading ? "Ingresando..." : "Entrar"}
          </button>
        </form>
        <div style={{ marginTop: 16, display: "flex", gap: 8 }}>
          <SocialButton label="Google" href={googleUrl} />
          <SocialButton label="Microsoft" href={microsoftUrl} />
        </div>
      </div>
    </div>
  );
}

function SocialButton({ label, href }: { label: string; href: string }) {
  if (!href) return null;
  return (
    <a style={styles.social} href={href}>
      {label}
    </a>
  );
}

const styles: Record<string, React.CSSProperties> = {
  container: {
    minHeight: "100vh",
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    padding: 24,
    background: "radial-gradient(circle at top, #1e293b, #0f172a)",
  },
  card: {
    width: "100%",
    maxWidth: 420,
    background: "#0b1224",
    border: "1px solid #1e293b",
    borderRadius: 12,
    padding: 24,
    boxShadow: "0 10px 50px rgba(0,0,0,0.4)",
  },
  form: { display: "flex", flexDirection: "column", gap: 12 },
  label: { display: "flex", flexDirection: "column", gap: 6, fontSize: 14 },
  input: {
    padding: "10px 12px",
    borderRadius: 8,
    border: "1px solid #1e293b",
    background: "#0f172a",
    color: "#e2e8f0",
    outline: "none",
  },
  button: {
    padding: "12px 14px",
    borderRadius: 8,
    border: "none",
    background: "#14b8a6",
    color: "#0b1224",
    fontWeight: 700,
    marginTop: 6,
  },
  social: {
    flex: 1,
    textAlign: "center",
    padding: "10px 12px",
    borderRadius: 8,
    border: "1px solid #1e293b",
    color: "#e2e8f0",
    background: "#111827",
  },
  error: {
    color: "#fca5a5",
    fontSize: 13,
  },
};
