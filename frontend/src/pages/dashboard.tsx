import { useEffect, useState } from "react";
import { useRouter } from "next/router";

import { apiFetch } from "../lib/api";
import { clearTokens, getTokens } from "../lib/session";

type User = {
  UserId?: string;
  username?: string;
  email?: string;
  status?: string;
};

export default function Dashboard() {
  const router = useRouter();
  const [users, setUsers] = useState<User[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!getTokens()) {
      router.replace("/login");
      return;
    }
    fetchUsers();
  }, []);

  async function fetchUsers() {
    setLoading(true);
    setError("");
    try {
      const res = await apiFetch<{ data: User[] }>("/users", { method: "GET" });
      setUsers(res.data || []);
    } catch (err: any) {
      setError(err?.message || "Error cargando usuarios");
    } finally {
      setLoading(false);
    }
  }

  async function handleCreateDemoUser() {
    setLoading(true);
    setError("");
    const payload = {
      username: `demo${Date.now()}`,
      name: "Demo",
      lastname: "User",
      email: `demo${Date.now()}@example.com`,
      phone: "+1-555-0100",
      status: "ACTIVE",
    };
    try {
      await apiFetch("/users", {
        method: "POST",
        body: payload,
        requireIdempotency: true,
      });
      fetchUsers();
    } catch (err: any) {
      setError(err?.message || "No se pudo crear el usuario");
      setLoading(false);
    }
  }

  function logout() {
    clearTokens();
    router.replace("/login");
  }

  return (
    <div style={styles.container}>
      <div style={styles.header}>
        <h1>Dashboard</h1>
        <div style={{ display: "flex", gap: 8 }}>
          <button style={styles.secondary} onClick={fetchUsers} disabled={loading}>
            Refrescar
          </button>
          <button style={styles.secondary} onClick={handleCreateDemoUser} disabled={loading}>
            Crear demo user
          </button>
          <button style={styles.danger} onClick={logout}>
            Salir
          </button>
        </div>
      </div>
      {error && <div style={styles.error}>{error}</div>}
      {loading ? (
        <div style={{ color: "#94a3b8" }}>Cargando...</div>
      ) : (
        <table style={styles.table}>
          <thead>
            <tr>
              <th>Username</th>
              <th>Email</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {users.map((u) => (
              <tr key={u.UserId || u.username}>
                <td>{u.username}</td>
                <td>{u.email}</td>
                <td>{u.status}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}

const styles: Record<string, React.CSSProperties> = {
  container: {
    minHeight: "100vh",
    background: "#0f172a",
    color: "#e2e8f0",
    padding: 24,
  },
  header: {
    display: "flex",
    alignItems: "center",
    justifyContent: "space-between",
    marginBottom: 16,
  },
  table: {
    width: "100%",
    borderCollapse: "collapse",
    background: "#0b1224",
    borderRadius: 8,
    overflow: "hidden",
  },
  error: { color: "#fca5a5", marginBottom: 12 },
  secondary: {
    padding: "10px 12px",
    borderRadius: 8,
    border: "1px solid #1e293b",
    background: "#111827",
    color: "#e2e8f0",
  },
  danger: {
    padding: "10px 12px",
    borderRadius: 8,
    border: "1px solid #7f1d1d",
    background: "#991b1b",
    color: "#f8fafc",
  },
};
