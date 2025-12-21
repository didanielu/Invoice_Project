import { useEffect } from "react";
import { useRouter } from "next/router";

export default function Callback() {
  const router = useRouter();

  useEffect(() => {
    // TODO: Exchange auth code for tokens if using Hosted UI
    router.replace("/login");
  }, [router]);

  return <p style={{ padding: 24 }}>Procesando autenticación...</p>;
}
